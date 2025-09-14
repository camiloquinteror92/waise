from flask import Blueprint, render_template, request, redirect, url_for, jsonify, session, flash, make_response
from .models import db, Player, Drill, PlayerAttempt, Card, PlayerSeat, PlayerStats, AnalysisReport, DrillResponse, SimulatorGame, SimulatorOpponent, SimulatorHand
from .ai_services import generate_poker_drill, analyze_player_action, get_cache_statistics, cleanup_old_cache
from .simulator_engine import PokerSimulatorEngine
import json
import random
from .stats_services import (
    update_player_stats, get_player_statistics, should_trigger_analysis, 
    generate_analysis_report, get_latest_analysis_report,
    extract_action_type_from_text, extract_bet_size_from_text,
    calculate_difficulty_rating, determine_correctness_from_feedback
)
import time
from datetime import datetime, date, timedelta

main = Blueprint('main', __name__)

@main.route('/')
def index():
    # Check if user is logged in
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    player = Player.query.get(player_id)
    
    if not player:
        session.clear()
        return redirect(url_for('main.login'))

    current_step = player.current_step
    current_drill = Drill.query.filter_by(step_number=current_step).first()

    if not current_drill:
        drill_data = generate_poker_drill(current_step)
        
        # Create drill with basic data
        current_drill = Drill(
            step_number=current_step, 
            scenario=drill_data['scenario'], 
            guideline=drill_data['guideline'],
            pot_size=drill_data.get('pot_size', 3),
            small_blind=drill_data.get('small_blind', 1),
            big_blind=drill_data.get('big_blind', 2),
            hero_stack=drill_data.get('hero_stack', 200),
            can_check=drill_data.get('can_check', False),
            call_amount=drill_data.get('call_amount', 0),
            min_raise=drill_data.get('min_raise', 4)
        )
        
        # Set hero cards
        if 'hero_cards' in drill_data:
            hero_cards = [Card(card['rank'], card['suit']) for card in drill_data['hero_cards']]
            current_drill.hero_cards = hero_cards
        
        # Set board cards
        if 'board_cards' in drill_data and drill_data['board_cards']:
            board_cards = [Card(card['rank'], card['suit']) for card in drill_data['board_cards']]
            current_drill.board_cards = board_cards
        
        # Set seat information
        if 'seats' in drill_data and drill_data['seats']:
            seats = [PlayerSeat(seat['position'], seat['stack'], seat.get('is_active', False), seat.get('cards_visible', False)) for seat in drill_data['seats']]
            current_drill.seats = seats
        
        db.session.add(current_drill)
        db.session.commit()

    last_attempt = PlayerAttempt.query.filter_by(player_id=player.id, drill_id=current_drill.id).order_by(PlayerAttempt.timestamp.desc()).first()
    
    # Pagination and filtering for history
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    filter_effectiveness = request.args.get('effectiveness', '', type=str)
    
    # Build query for attempts with filters
    query = PlayerAttempt.query.filter_by(player_id=player.id)
    
    if filter_effectiveness == 'excellent':
        query = query.filter(PlayerAttempt.effectiveness_percentage >= 75)
    elif filter_effectiveness == 'good':
        query = query.filter(PlayerAttempt.effectiveness_percentage >= 60, PlayerAttempt.effectiveness_percentage < 75)
    elif filter_effectiveness == 'marginal':
        query = query.filter(PlayerAttempt.effectiveness_percentage >= 40, PlayerAttempt.effectiveness_percentage < 60)
    elif filter_effectiveness == 'poor':
        query = query.filter(PlayerAttempt.effectiveness_percentage < 40)
    
    # Get paginated attempts
    attempts_pagination = query.order_by(PlayerAttempt.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    attempts = attempts_pagination.items
    
    # Add smart date formatting
    today = date.today()
    yesterday = today - timedelta(days=1)
    
    for attempt in attempts:
        attempt_date = attempt.timestamp.date()
        if attempt_date == today:
            attempt.date_label = "Hoy"
        elif attempt_date == yesterday:
            attempt.date_label = "Ayer"
        else:
            attempt.date_label = attempt.timestamp.strftime('%d/%m/%Y')

    response = make_response(render_template('index.html', 
                         player=player, 
                         current_drill=current_drill, 
                         last_attempt=last_attempt, 
                         attempts=attempts,
                         attempts_pagination=attempts_pagination,
                         current_page=page,
                         filter_effectiveness=filter_effectiveness))
    
    # Add no-cache headers to prevent browser from caching old JavaScript
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    
    return response


@main.route('/submit_action/<int:player_id>/<int:drill_id>', methods=['POST'])
def submit_action(player_id, drill_id):
    player_action = request.form['player_action']
    drill = Drill.query.get_or_404(drill_id)
    
    # Record start time if available
    start_time = request.form.get('start_time', type=float)
    time_taken = time.time() - start_time if start_time else None
    
    # Objective mathematical evaluation of the play FIRST
    from .poker_evaluator import evaluate_poker_action
    poker_evaluation = evaluate_poker_action(drill, player_action)
    
    effectiveness_percentage = poker_evaluation['effectiveness_percentage']
    hand_strength = poker_evaluation['hand_strength']
    
    # Then AI analysis with mathematical context
    ai_feedback = analyze_player_action(drill.scenario, player_action, effectiveness_percentage, hand_strength)
    
    # Extract additional information for statistics
    action_type = extract_action_type_from_text(player_action)
    action_size = extract_bet_size_from_text(player_action)
    difficulty_rating = calculate_difficulty_rating(drill)
    
    # Determine correctness based on mathematical effectiveness
    is_correct = effectiveness_percentage >= 60  # 60%+ is considered correct

    attempt = PlayerAttempt(
        player_id=player_id,
        drill_id=drill_id,
        player_action=player_action,
        ai_feedback=ai_feedback,
        action_type=action_type,
        action_size=action_size,
        is_correct=is_correct,
        difficulty_rating=difficulty_rating,
        time_taken=time_taken,
        effectiveness_percentage=effectiveness_percentage,
        hand_strength=hand_strength
    )
    db.session.add(attempt)
    db.session.commit()

    # Update player statistics
    update_player_stats(player_id, attempt)
    
    # Check if it's time to generate automatic analysis
    if should_trigger_analysis(player_id):
        generate_analysis_report(player_id)

    return redirect(url_for('main.index', player_id=player_id))


@main.route('/next_drill/<int:player_id>', methods=['POST'])
def next_drill(player_id):
    player = Player.query.get_or_404(player_id)
    player.current_step += 1
    db.session.commit()
    return redirect(url_for('main.index', player_id=player.id))


@main.route('/stats/<int:player_id>')
def player_stats(player_id):
    """Player statistics dashboard."""
    player = Player.query.get_or_404(player_id)
    stats = get_player_statistics(player_id)
    latest_analysis = get_latest_analysis_report(player_id)
    
    # Get recent attempts to display
    recent_attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(5).all()
    
    response = make_response(render_template('stats.html', 
                         player=player, 
                         stats=stats,
                         latest_analysis=latest_analysis,
                         recent_attempts=recent_attempts))
    
    # Add no-cache headers to prevent browser from caching old JavaScript
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'  
    response.headers['Expires'] = '0'
    
    return response


@main.route('/generate_analysis/<int:player_id>', methods=['POST'])
def generate_manual_analysis(player_id):
    """Generate manual analysis (without waiting for automatic drill count)."""
    player = Player.query.get_or_404(player_id)
    report = generate_analysis_report(player_id)
    
    if report:
        return redirect(url_for('main.player_stats', player_id=player_id))
    else:
        return redirect(url_for('main.player_stats', player_id=player_id, error='analysis_failed'))


@main.route('/api/stats/<int:player_id>')
def api_player_stats(player_id):
    """API endpoint to get statistics in JSON with proper error handling."""
    print(f"⚠️ API call to /api/stats/{player_id} (checking if player exists)")
    
    # Check if user exists first
    player = Player.query.get(player_id)
    if not player:
        print(f"❌ Player {player_id} NOT FOUND - returning error message")
        response = jsonify({
            'error': 'Player not found',
            'message': f'Player ID {player_id} does not exist. Please login with a valid account.',
            'player_id': player_id,
            'suggestion': 'Clear browser cache and login again'
        })
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response, 404
    
    # Try to get statistics for existing player
    try:
        stats = get_player_statistics(player_id)
        if stats:
            print(f"✅ Stats found for player {player_id} ({player.username})")
            response = jsonify(stats)
        else:
            print(f"ℹ️ No stats yet for player {player_id} ({player.username})")
            # Return empty stats structure if no drills completed yet
            response = jsonify({
                'total_drills': 0,
                'accuracy_rate': 0,
                'correct_actions': 0,
                'avg_time_per_decision': 0,
                'improvement_trend': 'insufficient_data',
                'message': 'No drills completed yet'
            })
        
        # Add no-cache headers
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
        
    except Exception as e:
        print(f"💥 Error getting stats for player {player_id}: {str(e)}")
        response = jsonify({'error': f'Error retrieving statistics: {str(e)}'})
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        return response, 500


@main.route('/admin/cache')
def admin_cache_stats():
    """Administration page to view cache statistics."""
    
    cache_stats = get_cache_statistics()
    
    # Get most used responses
    top_responses = DrillResponse.query.order_by(DrillResponse.usage_count.desc()).limit(10).all()
    
    # Get recent responses
    recent_responses = DrillResponse.query.order_by(DrillResponse.created_at.desc()).limit(5).all()
    
    return render_template('admin_cache.html', 
                         cache_stats=cache_stats,
                         top_responses=top_responses,
                         recent_responses=recent_responses)


@main.route('/admin/cache/cleanup', methods=['POST'])
def admin_cache_cleanup():
    """Clean old cache."""
    days = request.form.get('days', 30, type=int)
    cleaned_count = cleanup_old_cache(days)
    
    return redirect(url_for('main.admin_cache_stats', 
                          message=f'Deleted {cleaned_count} old responses'))


@main.route('/api/cache/stats')
def api_cache_stats():
    """API for cache statistics."""
    stats = get_cache_statistics()
    return jsonify(stats)


@main.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        player = Player.query.filter_by(username=username).first()
        
        if player and player.check_password(password):
            session['player_id'] = player.id
            session['username'] = player.username
            
            # Update last login
            player.last_login = datetime.utcnow()
            db.session.commit()
            
            flash(f'Welcome back, {player.username}!', 'success')
            return redirect(url_for('main.index'))
        else:
            flash('Incorrect username or password', 'error')
    
    return render_template('login.html')


@main.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        email = request.form.get('email', '').strip()
        
        # Check if user already exists
        if Player.query.filter_by(username=username).first():
            flash('User already exists', 'error')
            return render_template('register.html')
        
        # Check email if provided
        if email and Player.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        # Create new player
        new_player = Player(
            username=username,
            email=email if email else None
        )
        new_player.set_password(password)
        
        db.session.add(new_player)
        db.session.commit()
        
        # Automatic login
        session['player_id'] = new_player.id
        session['username'] = new_player.username
        
        flash(f'Account created successfully! Welcome, {username}!', 'success')
        return redirect(url_for('main.index'))
    
    return render_template('register.html')


@main.route('/logout')
def logout():
    """Logout."""
    username = session.get('username', 'User')
    session.clear()
    flash(f'See you later, {username}!', 'info')
    return redirect(url_for('main.login'))


# ============================================================================
# SIMULADOR DE POKER - RUTAS
# ============================================================================

def _start_new_hand(game_id, game, opponents, player_id):
    """Helper function to start a new hand."""
    # Clear previous session data
    for key in list(session.keys()):
        if key.startswith(f'game_{game_id}_'):
            del session[key]
            print(f"🧹 Cleared session key: {key}")

    # Get current hand number
    last_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
        SimulatorHand.hand_number.desc()
    ).first()
    hand_number = (last_hand.hand_number + 1) if last_hand else 1

    # Deal cards
    deck = PokerSimulatorEngine.create_deck()
    all_hole_cards, remaining_deck = PokerSimulatorEngine.deal_cards(
        deck, len(opponents) + 1
    )

    # Create new hand
    hero_cards = all_hole_cards[0]
    new_hand = SimulatorHand(
        game_id=game_id,
        player_id=player_id,
        hand_number=hand_number,
        hero_position=game.hero_position,
        starting_pot=game.small_blind + game.big_blind,
        hero_invested=0,
        street='preflop',
        hero_turn=True
    )
    new_hand.hero_cards_json = json.dumps([{'rank': c.rank, 'suit': c.suit} for c in hero_cards])

    db.session.add(new_hand)
    db.session.commit()

    print(f"🎯 Created new hand #{hand_number}")
    print(f"🃏 Hero cards: {[c.rank + c.suit[0].upper() for c in hero_cards]}")

    # Simulate preflop
    preflop_result = PokerSimulatorEngine.simulate_preflop_round(
        game, opponents, all_hole_cards
    )

    # Save session data
    session[f'game_{game_id}_preflop'] = preflop_result
    session[f'game_{game_id}_all_cards'] = [
        [{'rank': c.rank, 'suit': c.suit} for c in cards]
        for cards in all_hole_cards
    ]
    session[f'game_{game_id}_remaining_deck'] = [
        {'rank': c.rank, 'suit': c.suit} for c in remaining_deck
    ]

    return preflop_result


def _handle_postflop_street(game_id, game, current_hand, opponents):
    """Helper function to handle postflop streets."""
    street = current_hand.street
    print(f"🎯 Handling {street} street for hand #{current_hand.hand_number}")

    # Get current game state
    current_bet = session.get(f'game_{game_id}_current_bet', 0)
    pot_size = session.get(f'game_{game_id}_pot_size', current_hand.final_pot)
    active_players = session.get(f'game_{game_id}_active_players', [])

    # For now, keep it simple - hero acts first on each street
    # In a full implementation, this would handle betting rounds properly
    current_hand.hero_turn = True


def _complete_preflop_round(game_id, game, current_hand, opponents, hero_action, hero_amount):
    """Complete the preflop round with proper betting logic."""
    print(f"🎯 Completing preflop round after hero {hero_action} ${hero_amount}")

    # Get current preflop state
    preflop_result = session.get(f'game_{game_id}_preflop', {})
    all_cards_session = session.get(f'game_{game_id}_all_cards', [])
    remaining_deck = session.get(f'game_{game_id}_remaining_deck', [])

    # Reconstruct hole cards
    all_hole_cards = []
    if all_cards_session:
        for cards_data in all_cards_session:
            hand_cards = [Card(card['rank'], card['suit']) for card in cards_data]
            all_hole_cards.append(hand_cards)

    # Initialize preflop betting
    current_actions = preflop_result.get('actions', [])
    active_players = list(range(game.max_players))  # All players start active
    pot_size = game.small_blind + game.big_blind  # Initial pot with blinds

    # Set up blinds (button is typically position 5 in 6-max, SB=6, BB=1)
    if game.max_players == 6:
        button_pos = 5  # Standard button position
        small_blind_pos = 6  # SB after button
        big_blind_pos = 1   # BB after SB
    else:
        # Fallback for other table sizes
        button_pos = game.button_position or 1
        small_blind_pos = (button_pos % game.max_players) + 1
        big_blind_pos = (small_blind_pos % game.max_players) + 1

    game.button_position = button_pos  # Update game state

    print(f"🎯 Pre-flop setup:")
    print(f"  - Button: {game.button_position}")
    print(f"  - SB: {small_blind_pos} (${game.small_blind})")
    print(f"  - BB: {big_blind_pos} (${game.big_blind})")
    print(f"  - Hero: {game.hero_position}")

    # Add blind actions
    if small_blind_pos != game.hero_position:
        # Find SB opponent
        sb_opponent = next((opp for opp in opponents if opp.position == small_blind_pos), None)
        if sb_opponent:
            sb_action = {
                'player': sb_opponent.name,
                'position': small_blind_pos,
                'action': 'post_blind',
                'amount': game.small_blind
            }
            current_actions.append(sb_action)
            print(f"  👤 {sb_opponent.name} (SB): posts ${game.small_blind}")

    if big_blind_pos != game.hero_position:
        # Find BB opponent
        bb_opponent = next((opp for opp in opponents if opp.position == big_blind_pos), None)
        if bb_opponent:
            bb_action = {
                'player': bb_opponent.name,
                'position': big_blind_pos,
                'action': 'post_blind',
                'amount': game.big_blind
            }
            current_actions.append(bb_action)
            print(f"  👤 {bb_opponent.name} (BB): posts ${game.big_blind}")

    # Determine betting order (UTG to BB)
    betting_order = []
    for pos in range(1, game.max_players + 1):
        if pos >= 3:  # Start from UTG (position 3 in 6-max)
            betting_order.append(pos)
    betting_order.extend([1, 2])  # SB and BB act last

    # Current bet starts at BB amount
    current_bet = game.big_blind
    last_raiser = big_blind_pos

    print(f"🎯 Betting order: {betting_order}")
    print(f"🎯 Current bet: ${current_bet}")

    # Simulate preflop betting round
    for pos in betting_order:
        if pos == game.hero_position:
            # Hero's action (already taken)
            if hero_action == 'fold':
                if pos - 1 in active_players:
                    active_players.remove(pos - 1)  # Remove from active (0-based)
            elif hero_action in ['call', 'raise']:
                current_bet = max(current_bet, hero_amount)
                if hero_action == 'raise':
                    last_raiser = pos
            continue

        # Opponent's turn
        opponent = next((opp for opp in opponents if opp.position == pos), None)
        if not opponent or (pos - 1) not in active_players:
            continue

        hole_cards = all_hole_cards[pos - 1] if (pos - 1) < len(all_hole_cards) else []

        if hole_cards:
            bet_to_call = current_bet - (game.small_blind if pos == small_blind_pos else game.big_blind if pos == big_blind_pos else 0)

            # Opponent decision logic
            opp_action, opp_amount = _decide_opponent_action(
                opponent, hole_cards, bet_to_call, current_bet,
                pos, game, last_raiser, 'preflop', pot_size
            )

            action_record = {
                'player': opponent.name,
                'position': pos,
                'action': opp_action,
                'amount': opp_amount
            }
            current_actions.append(action_record)

            if opp_action == 'fold':
                if pos - 1 in active_players:
                    active_players.remove(pos - 1)
            elif opp_action in ['call', 'raise']:
                pot_size += opp_amount
                if opp_action == 'raise':
                    current_bet = opp_amount
                    last_raiser = pos

            print(f"  👤 {opponent.name} (pos {pos}): {opp_action} ${opp_amount}")

    # Update hand with final preflop actions
    current_hand.preflop_actions_json = json.dumps(current_actions)
    current_hand.final_pot = pot_size
    current_hand.hero_invested += hero_amount if hero_action in ['call', 'raise'] else 0

    # Move to flop
    current_hand.street = 'flop'
    print(f"🎯 Preflop complete! Moving to flop. Pot: ${pot_size}")

    # Deal flop cards
    if len(remaining_deck) >= 3:
        flop_cards = remaining_deck[:3]
        current_hand.board_cards_json = json.dumps(flop_cards)
        remaining_deck = remaining_deck[3:]
        session[f'game_{game_id}_remaining_deck'] = remaining_deck
        print(f"🃏 Flop dealt: {[card['rank']+card['suit'][0].upper() for card in flop_cards]}")

    # Set up flop betting round
    session[f'game_{game_id}_current_street'] = 'flop'
    session[f'game_{game_id}_current_bet'] = 0
    session[f'game_{game_id}_pot_size'] = pot_size
    session[f'game_{game_id}_active_players'] = active_players
    session[f'game_{game_id}_last_raiser'] = 0  # No raiser on flop yet
    current_hand.hero_turn = True

    game.last_played = datetime.utcnow()


def _start_new_preflop_round(game_id, game, current_hand, opponents):
    """Start a new preflop betting round."""
    print(f"🎯 Starting fresh preflop betting round")

    # Reconstruct hole cards
    all_cards_session = session.get(f'game_{game_id}_all_cards', [])
    all_hole_cards = []
    if all_cards_session:
        for cards_data in all_cards_session:
            hand_cards = [Card(card['rank'], card['suit']) for card in cards_data]
            all_hole_cards.append(hand_cards)

    # Initialize betting state
    actions = []
    active_players = list(range(game.max_players))

    # Set up blinds
    if game.max_players == 6:
        button_pos = 5
        small_blind_pos = 6
        big_blind_pos = 1
    else:
        button_pos = game.button_position or 1
        small_blind_pos = (button_pos % game.max_players) + 1
        big_blind_pos = (small_blind_pos % game.max_players) + 1

    # Add blind actions
    opponents_by_pos = {opp.position: opp for opp in opponents}
    if small_blind_pos != game.hero_position and small_blind_pos in opponents_by_pos:
        actions.append({
            'player': opponents_by_pos[small_blind_pos].name,
            'position': small_blind_pos,
            'action': 'post_blind',
            'amount': game.small_blind
        })

    if big_blind_pos != game.hero_position and big_blind_pos in opponents_by_pos:
        actions.append({
            'player': opponents_by_pos[big_blind_pos].name,
            'position': big_blind_pos,
            'action': 'post_blind',
            'amount': game.big_blind
        })

    # Initial pot and bet
    pot_size = game.small_blind + game.big_blind
    current_bet = game.big_blind

    return {
        'actions': actions,
        'active_players': active_players,
        'pot_size': pot_size,
        'current_bet': current_bet,
        'last_raiser': big_blind_pos,
        'hero_acted': False,
        'round_complete': False,
        'betting_round': 1  # First betting round
    }


def _is_betting_round_complete(preflop_result, game):
    """Check if the current betting round is complete."""
    actions = preflop_result.get('actions', [])
    active_players = preflop_result.get('active_players', [])
    current_bet = preflop_result.get('current_bet', 0)

    # Count actions by position (1-based)
    actions_by_position = {}
    for action in actions:
        if action['action'] not in ['post_blind']:
            actions_by_position[action['position']] = action

    print(f"🔍 Checking betting round completion:")
    print(f"  - Active players (0-based): {active_players}")
    print(f"  - Actions by position (1-based): {list(actions_by_position.keys())}")

    # Check if all active players have acted
    for pos_0based in active_players:
        pos_1based = pos_0based + 1  # Convert to 1-based
        if pos_1based not in actions_by_position:
            print(f"  - Player at position {pos_1based} has not acted yet")
            return False

    # Check if there's an unresolved raise
    last_raise_pos = None
    for action in reversed(actions):
        if action['action'] == 'raise':
            last_raise_pos = action['position']
            break

    if last_raise_pos:
        # Check if everyone after the raiser has acted
        # This is a simplified check - in real poker, we'd need to verify responses to the raise
        print(f"  - Last raise by position {last_raise_pos}, checking responses...")
        # For now, assume round is complete if all active players have acted
        pass

    print("✅ Betting round appears to be complete")
    return True


def _check_hero_wins_by_fold(preflop_result, game):
    """Check if all opponents have folded, leaving hero as the winner."""
    active_players = preflop_result.get('active_players', [])

    # Hero is always at position hero_position - 1 in active_players list
    hero_index = game.hero_position - 1

    # Check if hero is still active and no other players are active
    return hero_index in active_players and len(active_players) == 1


def _declare_hero_victory(game_id, game, current_hand, preflop_result):
    """Declare hero as the winner when all opponents fold."""
    pot_size = preflop_result.get('pot_size', 0)
    hero_invested = 0

    # Calculate how much hero invested
    for action in preflop_result.get('actions', []):
        if action.get('player') == 'Hero' and action.get('amount', 0) > 0:
            hero_invested += action.get('amount', 0)

    # Update hand result
    current_hand.hand_result = 'won'
    current_hand.amount_won = pot_size - hero_invested
    current_hand.final_pot = pot_size
    current_hand.hero_invested = hero_invested

    # Clear session data
    for key in list(session.keys()):
        if key.startswith(f'game_{game_id}_'):
            del session[key]

    # Update game stats
    game.total_hands += 1
    game.last_played = datetime.utcnow()

    print(f"🏆 Hero wins by fold! Pot: ${pot_size}, Hero invested: ${hero_invested}, Net win: ${current_hand.amount_won}")


def _simulate_preflop_round(game_id, game, current_hand, opponents):
    """Simulate the complete preflop betting round."""
    print(f"🎯 Simulating preflop round for hand #{current_hand.hand_number}")

    # Get current preflop state
    preflop_result = session.get(f'game_{game_id}_preflop', {})
    all_cards_session = session.get(f'game_{game_id}_all_cards', [])

    # Reconstruct hole cards
    all_hole_cards = []
    if all_cards_session:
        for cards_data in all_cards_session:
            hand_cards = [Card(card['rank'], card['suit']) for card in cards_data]
            all_hole_cards.append(hand_cards)

    # Initialize preflop betting
    actions = preflop_result.get('actions', [])
    active_players = list(range(game.max_players))  # All players start active
    pot_size = game.small_blind + game.big_blind  # Initial pot with blinds

    # Set up blinds (button is typically position 5 in 6-max)
    if game.max_players == 6:
        button_pos = 5
        small_blind_pos = 6
        big_blind_pos = 1
    else:
        button_pos = game.button_position or 1
        small_blind_pos = (button_pos % game.max_players) + 1
        big_blind_pos = (small_blind_pos % game.max_players) + 1

    print(f"🎯 Pre-flop setup:")
    print(f"  - Button: {button_pos}")
    print(f"  - SB: {small_blind_pos} (${game.small_blind})")
    print(f"  - BB: {big_blind_pos} (${game.big_blind})")
    print(f"  - Hero: {game.hero_position}")

    # Add blind actions
    opponents_by_pos = {opp.position: opp for opp in opponents}
    if small_blind_pos != game.hero_position and small_blind_pos in opponents_by_pos:
        sb_action = {
            'player': opponents_by_pos[small_blind_pos].name,
            'position': small_blind_pos,
            'action': 'post_blind',
            'amount': game.small_blind
        }
        actions.append(sb_action)
        print(f"  👤 {opponents_by_pos[small_blind_pos].name} (SB): posts ${game.small_blind}")

    if big_blind_pos != game.hero_position and big_blind_pos in opponents_by_pos:
        bb_action = {
            'player': opponents_by_pos[big_blind_pos].name,
            'position': big_blind_pos,
            'action': 'post_blind',
            'amount': game.big_blind
        }
        actions.append(bb_action)
        print(f"  👤 {opponents_by_pos[big_blind_pos].name} (BB): posts ${game.big_blind}")

    # Determine betting order (UTG to BB)
    betting_order = []
    for pos in range(1, game.max_players + 1):
        if pos >= 3:  # Start from UTG (position 3 in 6-max)
            betting_order.append(pos)
    betting_order.extend([1, 2])  # SB and BB act last

    current_bet = game.big_blind  # BB amount
    last_raiser = big_blind_pos

    print(f"🎯 Betting order: {betting_order}")

    # Simulate betting round
    hero_has_acted = False
    for pos in betting_order:
        if pos == game.hero_position:
            # Hero's turn - stop simulation and wait for hero action
            print(f"  🎯 Hero turn at position {pos}")
            hero_has_acted = preflop_result.get('hero_acted', False)

            result = {
                'actions': actions,
                'current_bet': current_bet,
                'pot_size': pot_size,
                'active_players': active_players,
                'hero_turn': True,
                'hero_acted': hero_has_acted,
                'round_complete': False,
                'last_raiser': last_raiser
            }
            return result

        # Opponent's turn
        if pos in opponents_by_pos:
            opponent = opponents_by_pos[pos]
            if pos in active_players:
                hole_cards = all_hole_cards[pos - 1] if (pos - 1) < len(all_hole_cards) else []

                if hole_cards:
                    bet_to_call = current_bet - (game.small_blind if pos == small_blind_pos else game.big_blind if pos == big_blind_pos else 0)

                    opp_action, opp_amount = _decide_opponent_action(
                        opponent, hole_cards, bet_to_call, current_bet,
                        pos, game, last_raiser, 'preflop', pot_size
                    )

                    action_record = {
                        'player': opponent.name,
                        'position': pos,
                        'action': opp_action,
                        'amount': opp_amount
                    }
                    actions.append(action_record)

                    if opp_action == 'fold':
                        if pos in active_players:
                            active_players.remove(pos)
                    elif opp_action in ['call', 'raise']:
                        pot_size += opp_amount
                        if opp_action == 'raise':
                            current_bet = opp_amount
                            last_raiser = pos

                    print(f"  👤 {opponent.name} (pos {pos}): {opp_action} ${opp_amount}")

    # If we get here, all players have acted (shouldn't happen in normal flow)
    return {
        'actions': actions,
        'current_bet': current_bet,
        'pot_size': pot_size,
        'active_players': active_players,
        'hero_turn': False,
        'hero_acted': True,
        'round_complete': True,
        'last_raiser': last_raiser
    }


def _move_to_flop(game_id, game, current_hand, preflop_result):
    """Move from preflop to flop after betting round is complete."""
    print(f"🎯 Moving to flop after preflop completion")

    remaining_deck = session.get(f'game_{game_id}_remaining_deck', [])
    pot_size = preflop_result.get('pot_size', current_hand.final_pot)

    # Update hand with final preflop data
    current_hand.preflop_actions_json = json.dumps(preflop_result.get('actions', []))
    current_hand.final_pot = pot_size

    # Move to flop
    current_hand.street = 'flop'
    if len(remaining_deck) >= 3:
        flop_cards = remaining_deck[:3]
        current_hand.board_cards_json = json.dumps(flop_cards)
        remaining_deck = remaining_deck[3:]
        session[f'game_{game_id}_remaining_deck'] = remaining_deck
        print(f"🃏 Flop dealt: {[card['rank']+card['suit'][0].upper() for card in flop_cards]}")

    # Set up flop betting
    session[f'game_{game_id}_current_street'] = 'flop'
    session[f'game_{game_id}_current_bet'] = 0
    session[f'game_{game_id}_pot_size'] = pot_size
    session[f'game_{game_id}_active_players'] = preflop_result.get('active_players', [])
    current_hand.hero_turn = True

    game.last_played = datetime.utcnow()


def _process_preflop_hero_action(game_id, game, current_hand, opponents, hero_action, hero_amount):
    """Process hero's preflop action and determine next steps."""
    print(f"🎯 Processing hero preflop action: {hero_action} ${hero_amount}")

    # Get current preflop state
    preflop_result = session.get(f'game_{game_id}_preflop', {})
    if not preflop_result:
        print("❌ No preflop state found!")
        return

    # Add hero's action to the preflop actions
    hero_action_record = {
        'player': 'Hero',
        'position': game.hero_position,
        'action': hero_action,
        'amount': hero_amount
    }
    preflop_result['actions'].append(hero_action_record)
    preflop_result['hero_acted'] = True

    # Update pot and bet based on hero's action
    if hero_action in ['call', 'raise']:
        preflop_result['pot_size'] += hero_amount
        if hero_action == 'raise':
            preflop_result['current_bet'] = hero_amount
            preflop_result['last_raiser'] = game.hero_position

    # Update active players if hero folded
    if hero_action == 'fold':
        if game.hero_position - 1 in preflop_result['active_players']:
            preflop_result['active_players'].remove(game.hero_position - 1)

    # Now simulate opponents' responses
    _simulate_opponents_response(game_id, game, current_hand, opponents, preflop_result)

    # Check if only hero remains (all others folded)
    if _check_hero_wins_by_fold(preflop_result, game):
        print("🏆 All opponents folded! Hero wins!")
        _declare_hero_victory(game_id, game, current_hand, preflop_result)
        return

    # Special case: If hero is SB (pos 1) or BB (pos 2), and no opponents responded,
    # then the betting round is complete (they are the last to act)
    if game.hero_position in [1, 2]:
        print(f"🎯 Hero is in late position ({game.hero_position}), checking if round is complete")
        if _is_betting_round_complete(preflop_result, game):
            print("✅ Preflop betting round complete, moving to flop")
            _move_to_flop(game_id, game, current_hand, preflop_result)
            return

    # Check if betting round is complete
    if _is_betting_round_complete(preflop_result, game):
        print("✅ Preflop betting round complete, moving to flop")
        _move_to_flop(game_id, game, current_hand, preflop_result)
    else:
        print("🔄 Preflop betting round continues - waiting for more responses")
        # Reset hero_acted to allow another hero action if needed
        preflop_result['hero_acted'] = False

    # Save updated state
    session[f'game_{game_id}_preflop'] = preflop_result


def _simulate_opponents_response(game_id, game, current_hand, opponents, preflop_result):
    """Simulate opponents' responses to hero's action."""
    print("🤖 Simulating opponents' responses to hero's action")

    # Get current state
    actions = preflop_result['actions']
    active_players = preflop_result['active_players']
    current_bet = preflop_result['current_bet']
    pot_size = preflop_result['pot_size']

    # Get hole cards
    all_cards_session = session.get(f'game_{game_id}_all_cards', [])
    all_hole_cards = []
    if all_cards_session:
        for cards_data in all_cards_session:
            hand_cards = [Card(card['rank'], card['suit']) for card in cards_data]
            all_hole_cards.append(hand_cards)

    # Set up blinds for calculations
    if game.max_players == 6:
        button_pos = 5
        small_blind_pos = 6
        big_blind_pos = 1
    else:
        button_pos = game.button_position or 1
        small_blind_pos = (button_pos % game.max_players) + 1
        big_blind_pos = (small_blind_pos % game.max_players) + 1

    # Find opponents who need to respond
    opponents_by_pos = {opp.position: opp for opp in opponents}
    betting_order = []
    for pos in range(1, game.max_players + 1):
        if pos >= 3:  # Start from UTG
            betting_order.append(pos)
    betting_order.extend([1, 2])  # SB and BB

    hero_index = betting_order.index(game.hero_position)

    # Opponents after hero in this betting round
    remaining_opponents = []
    for i in range(hero_index + 1, len(betting_order)):
        pos = betting_order[i]
        if pos in opponents_by_pos and (pos - 1) in active_players:
            remaining_opponents.append(pos)

    print(f"🎯 Opponents to respond: {remaining_opponents}")

    # If no opponents to respond, the betting round might be complete
    if not remaining_opponents:
        print("✅ No opponents left to respond - betting round may be complete")
        return

    # Simulate each opponent's response
    for pos in remaining_opponents:
        opponent = opponents_by_pos[pos]
        hole_cards = all_hole_cards[pos - 1] if (pos - 1) < len(all_hole_cards) else []

        if hole_cards:
            bet_to_call = current_bet - (game.small_blind if pos == small_blind_pos else game.big_blind if pos == big_blind_pos else 0)
            bet_to_call = max(0, bet_to_call)

            opp_action, opp_amount = _decide_opponent_action(
                opponent, hole_cards, bet_to_call, current_bet,
                pos, game, preflop_result.get('last_raiser', 1), 'preflop', pot_size
            )

            action_record = {
                'player': opponent.name,
                'position': pos,
                'action': opp_action,
                'amount': opp_amount
            }
            actions.append(action_record)

            if opp_action == 'fold':
                if pos - 1 in active_players:
                    active_players.remove(pos - 1)
            elif opp_action in ['call', 'raise']:
                pot_size += opp_amount
                if opp_action == 'raise':
                    current_bet = opp_amount
                    preflop_result['last_raiser'] = pos

            print(f"  👤 {opponent.name} (pos {pos}): {opp_action} ${opp_amount}")

    # Update the preflop result
    preflop_result['pot_size'] = pot_size
    preflop_result['current_bet'] = current_bet

    # Check if only hero remains after opponent actions
    if _check_hero_wins_by_fold(preflop_result, game):
        print("🏆 All opponents folded during responses! Hero wins!")
        _declare_hero_victory(game_id, game, current_hand, preflop_result)


def _complete_preflop_after_hero_action(game_id, game, current_hand, opponents, hero_action, hero_amount):
    """Complete preflop after hero action by simulating remaining opponents."""
    print(f"🎯 Completing preflop after hero {hero_action} ${hero_amount}")

    # Get current state
    preflop_result = session.get(f'game_{game_id}_preflop', {})
    all_cards_session = session.get(f'game_{game_id}_all_cards', [])
    remaining_deck = session.get(f'game_{game_id}_remaining_deck', [])

    # Reconstruct hole cards
    all_hole_cards = []
    if all_cards_session:
        for cards_data in all_cards_session:
            hand_cards = [Card(card['rank'], card['suit']) for card in cards_data]
            all_hole_cards.append(hand_cards)

    # Get current betting state
    actions = preflop_result.get('actions', [])
    active_players = preflop_result.get('active_players', list(range(game.max_players)))
    current_bet = max(preflop_result.get('current_bet', game.big_blind), hero_amount if hero_action == 'raise' else preflop_result.get('current_bet', game.big_blind))
    pot_size = preflop_result.get('pot_size', game.small_blind + game.big_blind) + hero_amount
    last_raiser = preflop_result.get('last_raiser', game.hero_position if hero_action == 'raise' else 1)

    # Set up blinds
    if game.max_players == 6:
        button_pos = 5
        small_blind_pos = 6
        big_blind_pos = 1
    else:
        button_pos = game.button_position or 1
        small_blind_pos = (button_pos % game.max_players) + 1
        big_blind_pos = (small_blind_pos % game.max_players) + 1

    # Find opponents who act after hero
    betting_order = []
    for pos in range(1, game.max_players + 1):
        if pos >= 3:  # Start from UTG
            betting_order.append(pos)
    betting_order.extend([1, 2])  # SB and BB

    hero_index = betting_order.index(game.hero_position)
    remaining_positions = betting_order[hero_index + 1:]  # Positions after hero

    opponents_by_pos = {opp.position: opp for opp in opponents}

    print(f"🎲 Simulating opponents after hero (positions: {remaining_positions})")

    # Simulate remaining opponents
    for pos in remaining_positions:
        if pos in opponents_by_pos and pos in active_players:
            opponent = opponents_by_pos[pos]
            hole_cards = all_hole_cards[pos - 1] if (pos - 1) < len(all_hole_cards) else []

            if hole_cards:
                bet_to_call = current_bet - (game.small_blind if pos == small_blind_pos else game.big_blind if pos == big_blind_pos else 0)

                opp_action, opp_amount = _decide_opponent_action(
                    opponent, hole_cards, bet_to_call, current_bet,
                    pos, game, last_raiser, 'preflop', pot_size
                )

                action_record = {
                    'player': opponent.name,
                    'position': pos,
                    'action': opp_action,
                    'amount': opp_amount
                }
                actions.append(action_record)

                if opp_action == 'fold':
                    if pos in active_players:
                        active_players.remove(pos)
                elif opp_action in ['call', 'raise']:
                    pot_size += opp_amount
                    if opp_action == 'raise':
                        current_bet = opp_amount
                        last_raiser = pos

                print(f"  👤 {opponent.name} (pos {pos}): {opp_action} ${opp_amount}")

    # Update preflop result
    preflop_result.update({
        'actions': actions,
        'current_bet': current_bet,
        'pot_size': pot_size,
        'active_players': active_players,
        'round_complete': True,
        'last_raiser': last_raiser
    })
    session[f'game_{game_id}_preflop'] = preflop_result

    # Move to flop
    _move_to_flop(game_id, game, current_hand, preflop_result)


def _decide_opponent_action(opponent, hole_cards, bet_to_call, current_bet, position, game, last_raiser, street, current_pot=0):
    """Decide what action an opponent should take based on their personality and situation."""
    if not hole_cards or len(hole_cards) != 2:
        return 'fold', 0

    # Convert cards to hand strength (simplified)
    card1, card2 = hole_cards
    ranks = [card1.rank, card2.rank]
    suits = [card1.suit, card2.suit]

    # Basic hand evaluation
    is_pocket_pair = ranks[0] == ranks[1]
    is_suited = suits[0] == suits[1]

    # Convert ranks to comparable values for high card
    rank_values = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
    rank_nums = [rank_values.get(str(r), 2) for r in ranks]
    high_card = max(rank_nums)

    # Position bonus (later positions can play more hands)
    position_multiplier = 1.0
    if position >= 4:  # Button or Cutoff
        position_multiplier = 1.3
    elif position == 3:  # Hijack
        position_multiplier = 1.2
    elif position <= 2:  # Blinds
        position_multiplier = 0.8

    # Tightness affects how many hands they play
    tightness_threshold = opponent.tightness / 100.0 * position_multiplier

    # Basic hand strength score (0-1)
    hand_strength = 0.0

    if is_pocket_pair:
        if rank_nums[0] >= 11:  # J, Q, K, A
            hand_strength = 0.9
        elif rank_nums[0] >= 8:  # 8, 9, 10
            hand_strength = 0.7
        else:
            hand_strength = 0.5
    elif is_suited and high_card >= 12:  # A, K, Q suited
        hand_strength = 0.7
    elif high_card >= 13:  # A, K
        hand_strength = 0.6
    elif high_card == 12 and is_suited:  # Q suited
        hand_strength = 0.5
    else:
        hand_strength = 0.3

    # Adjust for suited bonus
    if is_suited and not is_pocket_pair:
        hand_strength += 0.1

    print(f"  🤖 {opponent.name}: Hand strength {hand_strength:.2f}, tightness threshold {tightness_threshold:.2f}")

    # Decision making
    if hand_strength < tightness_threshold and bet_to_call > 0:
        # Weak hand and facing bet - likely fold
        fold_probability = 0.7 + (opponent.fold_to_pressure / 100.0) * 0.2
        if random.random() < fold_probability:
            return 'fold', 0

    # If we have a decent hand or no bet to call
    if bet_to_call == 0:
        # No bet to call - check or bet based on aggression
        if random.random() < (opponent.aggression / 100.0):
            # Bet
            bet_size = max(game.big_blind, game.big_blind * 3)  # 3x BB bet
            return 'raise', bet_size
        else:
            return 'check', 0
    else:
        # Facing a bet - call, raise, or fold
        aggression_roll = random.random()
        aggression_threshold = opponent.aggression / 100.0

        if aggression_roll < aggression_threshold * 0.3:
            # Raise
            raise_amount = current_bet * 2
            return 'raise', raise_amount
        elif aggression_roll < aggression_threshold * 0.8 or hand_strength > 0.6:
            # Call with decent hands or moderate aggression
            return 'call', bet_to_call
        else:
            # Fold
            return 'fold', 0


def _advance_to_next_street(game_id, game, current_hand, opponents, hero_action, hero_amount):
    """Helper function to advance to the next street after hero action."""
    print(f"🎯 Advancing from {current_hand.street} after hero {hero_action} ${hero_amount}")

    # Get current state
    current_street = current_hand.street
    remaining_deck = session.get(f'game_{game_id}_remaining_deck', [])
    pot_size = current_hand.final_pot

    if current_street == 'flop':
        # Move to turn
        current_hand.street = 'turn'
        if len(remaining_deck) >= 1:
            turn_card = remaining_deck[0]
            board_cards = json.loads(current_hand.board_cards_json or '[]')
            board_cards.append(turn_card)
            current_hand.board_cards_json = json.dumps(board_cards)
            remaining_deck = remaining_deck[1:]
            session[f'game_{game_id}_remaining_deck'] = remaining_deck
            print(f"🃏 Turn: {turn_card['rank']+turn_card['suit'][0].upper()}")

    elif current_street == 'turn':
        # Move to river
        current_hand.street = 'river'
        if len(remaining_deck) >= 1:
            river_card = remaining_deck[0]
            board_cards = json.loads(current_hand.board_cards_json or '[]')
            board_cards.append(river_card)
            current_hand.board_cards_json = json.dumps(board_cards)
            remaining_deck = remaining_deck[1:]
            session[f'game_{game_id}_remaining_deck'] = remaining_deck
            print(f"🃏 River: {river_card['rank']+river_card['suit'][0].upper()}")

    else:
        # River complete - go to showdown
        print(f"🎯 Showdown! Final pot: ${pot_size}")
        hero_wins = random.random() < 0.6  # 60% win rate for simplicity
        current_hand.hand_result = 'won' if hero_wins else 'lost'
        current_hand.amount_won = pot_size if hero_wins else 0

        # Clear session
        for key in list(session.keys()):
            if key.startswith(f'game_{game_id}_'):
                del session[key]

        # Update game stats
        game.total_hands += 1
        game.last_played = datetime.utcnow()
        return

    # Check if only hero remains after street change
    active_players = session.get(f'game_{game_id}_active_players', [])
    if len(active_players) == 1 and game.hero_position - 1 in active_players:
        print("🏆 All opponents folded during betting round! Hero wins!")
        _declare_hero_victory_postflop(game_id, game, current_hand)
        return

    # Set up next betting round
    session[f'game_{game_id}_current_street'] = current_hand.street
    session[f'game_{game_id}_current_bet'] = 0
    session[f'game_{game_id}_pot_size'] = pot_size
    current_hand.hero_turn = True  # Hero acts first on new street

    game.last_played = datetime.utcnow()


def _declare_hero_victory_postflop(game_id, game, current_hand):
    """Declare hero victory when all opponents fold during postflop betting."""
    pot_size = session.get(f'game_{game_id}_pot_size', current_hand.final_pot)
    hero_invested = current_hand.hero_invested

    # Update hand result
    current_hand.hand_result = 'won'
    current_hand.amount_won = pot_size - hero_invested
    current_hand.final_pot = pot_size

    # Clear session data
    for key in list(session.keys()):
        if key.startswith(f'game_{game_id}_'):
            del session[key]

    # Update game stats
    game.total_hands += 1
    game.last_played = datetime.utcnow()

    print(f"🏆 Hero wins by fold on {current_hand.street}! Pot: ${pot_size}, Hero invested: ${hero_invested}, Net win: ${current_hand.amount_won}")


@main.route('/simulator')
def simulator():
    """Página principal del simulador de poker."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    player = Player.query.get(player_id)
    
    if not player:
        session.clear()
        return redirect(url_for('main.login'))
    
    # Obtener juegos activos del jugador
    active_games = SimulatorGame.query.filter_by(player_id=player_id, is_active=True).all()
    
    # Obtener estadísticas del simulador
    total_games = SimulatorGame.query.filter_by(player_id=player_id).count()
    total_hands = db.session.query(SimulatorHand).join(SimulatorGame).filter(
        SimulatorGame.player_id == player_id
    ).count()
    
    return render_template('poker_simulator.html', 
                         player=player,
                         active_games=active_games,
                         total_games=total_games,
                         total_hands=total_hands)


@main.route('/simulator/create', methods=['GET', 'POST'])
def create_simulator_game():
    """Crear un nuevo juego de simulador."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    if request.method == 'POST':
        player_id = session['player_id']
        
        game_name = request.form['game_name']
        stakes = request.form.get('stakes', '1/2')
        max_players = int(request.form.get('max_players', 6))
        small_blind = int(request.form.get('small_blind', 1))
        big_blind = int(request.form.get('big_blind', 2))
        hero_stack = int(request.form.get('hero_stack', 200))
        hero_position = int(request.form.get('hero_position', 1))
        
        # Crear el juego
        new_game = SimulatorGame(
            player_id=player_id,
            game_name=game_name,
            stakes=stakes,
            max_players=max_players,
            small_blind=small_blind,
            big_blind=big_blind,
            hero_stack=hero_stack,
            hero_position=hero_position
        )
        
        db.session.add(new_game)
        db.session.flush()  # Para obtener el ID
        
        # Crear oponentes por defecto
        print(f"🎯 Creating {max_players - 1} opponents for game {new_game.id}")
        print(f"🏠 Hero position: {hero_position}, Max players: {max_players}")
        opponents = PokerSimulatorEngine.create_default_opponents(
            new_game.id, max_players - 1, hero_position, max_players
        )
        print(f"📊 Created opponents: {len(opponents)}")
        
        for opponent in opponents:
            print(f"  - Adding {opponent.name} at position {opponent.position}")
            db.session.add(opponent)
        
        db.session.commit()
        print(f"✅ Game and opponents saved to database")
        
        flash(f'Game "{game_name}" created successfully!', 'success')
        return redirect(url_for('main.simulator_game', game_id=new_game.id))
    
    return render_template('simulator_create.html')


@main.route('/simulator/game/<int:game_id>')
def simulator_game(game_id):
    """Mesa de juego del simulador."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    game = SimulatorGame.query.filter_by(id=game_id, player_id=player_id).first()
    
    if not game:
        flash('Game not found', 'error')
        return redirect(url_for('main.simulator'))
    
    # Obtener oponentes
    opponents = SimulatorOpponent.query.filter_by(game_id=game_id, is_active=True).all()
    print(f"🔍 Loading game {game_id}: Found {len(opponents)} opponents")
    
    # Si no hay oponentes o hay duplicados, limpiar y recrear
    if not opponents or len(opponents) != game.max_players - 1:
        print(f"⚠️ Cleaning up opponents for game {game_id}...")
        
        # Eliminar todos los oponentes existentes para este juego
        SimulatorOpponent.query.filter_by(game_id=game_id).delete()
        db.session.commit()
        
        print(f"🧹 Creating fresh opponents...")
        opponents = PokerSimulatorEngine.create_default_opponents(
            game_id, game.max_players - 1, game.hero_position, game.max_players
        )
        for opponent in opponents:
            db.session.add(opponent)
        db.session.commit()
        print(f"✅ Created {len(opponents)} fresh opponents")
        
        # Recargar los oponentes desde la base de datos
        opponents = SimulatorOpponent.query.filter_by(game_id=game_id, is_active=True).all()
    
    print(f"📋 Final opponent list:")
    for opp in opponents:
        print(f"  - {opp.name} at position {opp.position} (active: {opp.is_active})")
    
    # Obtener la última mano si existe
    current_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
        SimulatorHand.hand_number.desc()
    ).first()
    
    print(f"🎯 Current hand status:")
    print(f"  - Current hand exists: {current_hand is not None}")
    if current_hand:
        print(f"  - Hand number: {current_hand.hand_number}")
        print(f"  - Hand result: {current_hand.hand_result}")
        print(f"  - Hero cards: {len(current_hand.hero_cards) if current_hand.hero_cards else 0}")
    
    # Handle hand state based on current street
    if not current_hand or current_hand.hand_result:
        # Start new hand - preflop
        print(f"🎯 Starting new hand")
        _start_new_hand(game_id, game, opponents, player_id)
        current_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
            SimulatorHand.hand_number.desc()
        ).first()
        preflop_result = session.get(f'game_{game_id}_preflop', {})

    elif current_hand.street == 'preflop':
        # Handle preflop betting round
        print(f"🔄 Handling preflop")
        preflop_result = session.get(f'game_{game_id}_preflop', {})

        # If preflop result doesn't exist, start new preflop round
        if not preflop_result:
            print(f"🎯 Starting new preflop round")
            preflop_result = _start_new_preflop_round(game_id, game, current_hand, opponents)
            session[f'game_{game_id}_preflop'] = preflop_result

        # If hero has already acted in this round, check if round is complete
        if preflop_result.get('hero_acted', False):
            # Check if the betting round is complete
            if _is_betting_round_complete(preflop_result, game):
                print(f"🎯 Preflop betting round complete, moving to flop")
                _move_to_flop(game_id, game, current_hand, preflop_result)
                # Reload current_hand after the update
                current_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
                    SimulatorHand.hand_number.desc()
                ).first()
            else:
                print(f"🔄 Preflop betting round continues, hero already acted")

    elif current_hand.street in ['flop', 'turn', 'river']:
        # Handle postflop streets
        print(f"🎯 Handling {current_hand.street} street")
        preflop_result = session.get(f'game_{game_id}_preflop', {})
        _handle_postflop_street(game_id, game, current_hand, opponents)

    else:
        # Fallback - restart hand
        print(f"⚠️ Unknown state, restarting hand")
        _start_new_hand(game_id, game, opponents, player_id)
        current_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
            SimulatorHand.hand_number.desc()
        ).first()
        preflop_result = session.get(f'game_{game_id}_preflop', {})
    
    # Prepare session data for template
    current_bet = session.get(f'game_{game_id}_current_bet', 0)
    pot_size = session.get(f'game_{game_id}_pot_size', 0)

    response = make_response(render_template('poker_simulator.html',
                                           player=Player.query.get(player_id),
                                           game=game,
                                           opponents=opponents,
                                           current_hand=current_hand,
                                           preflop_result=preflop_result,
                                           session_current_bet=current_bet,
                                           session_pot_size=pot_size))
    
    # Add no-cache headers
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    
    return response


@main.route('/simulator/game/<int:game_id>/action', methods=['POST'])
def simulator_action(game_id):
    """Procesar acción del héroe en el simulador."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    game = SimulatorGame.query.filter_by(id=game_id, player_id=player_id).first()
    
    if not game:
        return jsonify({'error': 'Game not found'}), 404
    
    action = request.form.get('action')
    amount = int(request.form.get('amount', 0))
    
    # Obtener oponentes
    opponents = SimulatorOpponent.query.filter_by(game_id=game_id, is_active=True).all()
    
    # Obtener mano actual
    current_hand = SimulatorHand.query.filter_by(game_id=game_id).order_by(
        SimulatorHand.hand_number.desc()
    ).first()
    
    if not current_hand:
        return jsonify({'error': 'No active hand'}), 400
    
    # Save hero action based on current street
    if current_hand.street == 'preflop':
        actions = json.loads(current_hand.preflop_actions_json or '[]')
    elif current_hand.street == 'flop':
        actions = json.loads(current_hand.flop_actions_json or '[]')
    elif current_hand.street == 'turn':
        actions = json.loads(current_hand.turn_actions_json or '[]')
    else:  # river
        actions = json.loads(current_hand.river_actions_json or '[]')

    hero_action = {
        'player': 'Hero',
        'action': action,
        'amount': amount,
        'timestamp': datetime.utcnow().isoformat()
    }
    actions.append(hero_action)

    # Save back to correct field
    if current_hand.street == 'preflop':
        current_hand.preflop_actions_json = json.dumps(actions)
    elif current_hand.street == 'flop':
        current_hand.flop_actions_json = json.dumps(actions)
    elif current_hand.street == 'turn':
        current_hand.turn_actions_json = json.dumps(actions)
    else:  # river
        current_hand.river_actions_json = json.dumps(actions)

    # Update hero investment and pot
    if action in ['call', 'raise']:
        current_hand.hero_invested += amount
        current_hand.final_pot += amount
    
    print(f"🎯 Hero action: {action} ${amount}")
    
    # Handle action based on current street
    if action == 'fold':
        # Hero folded - end the hand
        current_hand.hand_result = 'folded'
        current_hand.amount_won = 0

        # Clear session
        for key in list(session.keys()):
            if key.startswith(f'game_{game_id}_'):
                del session[key]

        # Update game stats
        game.total_hands += 1
        game.last_played = datetime.utcnow()

    else:
        # Handle action based on current street
        if current_hand.street == 'preflop':
            # Process hero's preflop action
            _process_preflop_hero_action(game_id, game, current_hand, opponents, action, amount)
        else:
            # Handle postflop streets
            _advance_to_next_street(game_id, game, current_hand, opponents, action, amount)

    # Commit all changes to database
    db.session.commit()

    return redirect(url_for('main.simulator_game', game_id=game_id))


@main.route('/simulator/game/<int:game_id>/configure', methods=['GET', 'POST'])
def configure_simulator_game(game_id):
    """Configurar oponentes del juego."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    game = SimulatorGame.query.filter_by(id=game_id, player_id=player_id).first()
    
    if not game:
        flash('Game not found', 'error')
        return redirect(url_for('main.simulator'))
    
    if request.method == 'POST':
        # Actualizar configuración de oponentes
        opponents = SimulatorOpponent.query.filter_by(game_id=game_id).all()
        
        for opponent in opponents:
            prefix = f'opponent_{opponent.id}_'
            
            opponent.name = request.form.get(f'{prefix}name', opponent.name)
            opponent.tightness = int(request.form.get(f'{prefix}tightness', opponent.tightness))
            opponent.aggression = int(request.form.get(f'{prefix}aggression', opponent.aggression))
            opponent.bluff_frequency = int(request.form.get(f'{prefix}bluff_frequency', opponent.bluff_frequency))
            opponent.fold_to_pressure = int(request.form.get(f'{prefix}fold_to_pressure', opponent.fold_to_pressure))
            
        db.session.commit()
        flash('Opponent configuration updated!', 'success')
        return redirect(url_for('main.simulator_game', game_id=game_id))
    
    opponents = SimulatorOpponent.query.filter_by(game_id=game_id).all()
    return render_template('simulator_configure.html', game=game, opponents=opponents)


@main.route('/simulator/history')
def simulator_history():
    """Historial de manos del simulador para análisis."""
    if 'player_id' not in session:
        return redirect(url_for('main.login'))
    
    player_id = session['player_id']
    player = Player.query.get(player_id)
    
    if not player:
        session.clear()
        return redirect(url_for('main.login'))
    
    # Paginación
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    # Obtener manos jugadas
    hands_query = db.session.query(SimulatorHand).join(SimulatorGame).filter(
        SimulatorGame.player_id == player_id,
        SimulatorHand.hand_result.isnot(None)  # Solo manos completadas
    ).order_by(SimulatorHand.played_at.desc())
    
    hands_pagination = hands_query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Estadísticas básicas
    total_hands = hands_query.count()
    won_hands = hands_query.filter(SimulatorHand.hand_result == 'won').count()
    folded_hands = hands_query.filter(SimulatorHand.hand_result == 'folded').count()
    
    win_rate = (won_hands / total_hands * 100) if total_hands > 0 else 0
    fold_rate = (folded_hands / total_hands * 100) if total_hands > 0 else 0
    
    return render_template('simulator_history.html',
                         player=player,
                         hands=hands_pagination.items,
                         pagination=hands_pagination,
                         total_hands=total_hands,
                         won_hands=won_hands,
                         folded_hands=folded_hands,
                         win_rate=win_rate,
                         fold_rate=fold_rate)
