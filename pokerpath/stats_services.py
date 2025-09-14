from .models import db, PlayerStats, PlayerAttempt, AnalysisReport, Player
from datetime import datetime
import json
from flask import current_app


def update_player_stats(player_id, attempt):
    """Updates player statistics after each attempt with enhanced tracking."""
    stats = PlayerStats.query.filter_by(player_id=player_id).first()
    
    if not stats:
        stats = PlayerStats(player_id=player_id)
        db.session.add(stats)
    
    # Ensure values are not None
    if stats.total_drills is None:
        stats.total_drills = 0
    if stats.drills_since_last_analysis is None:
        stats.drills_since_last_analysis = 0
    if stats.correct_actions is None:
        stats.correct_actions = 0
    if stats.avg_time_per_decision is None:
        stats.avg_time_per_decision = 0.0
    
    # Update general statistics
    stats.total_drills += 1
    stats.drills_since_last_analysis += 1
    
    if attempt.is_correct:
        stats.correct_actions += 1
    
    stats.accuracy_rate = (stats.correct_actions / stats.total_drills) * 100
    
    # Update average time
    if attempt.time_taken:
        total_time = (stats.avg_time_per_decision * (stats.total_drills - 1)) + attempt.time_taken
        stats.avg_time_per_decision = total_time / stats.total_drills
    
    # Ensure action counters are not None
    if stats.fold_count is None:
        stats.fold_count = 0
    if stats.call_count is None:
        stats.call_count = 0
    if stats.raise_count is None:
        stats.raise_count = 0
    if stats.check_count is None:
        stats.check_count = 0
    
    # Update statistics by action type
    if attempt.action_type:
        if attempt.action_type == 'fold':
            stats.fold_count += 1
        elif attempt.action_type == 'call':
            stats.call_count += 1
        elif attempt.action_type == 'raise':
            stats.raise_count += 1
        elif attempt.action_type == 'check':
            stats.check_count += 1
    
    # Ensure difficulty counters are not None
    if stats.easy_drills_total is None:
        stats.easy_drills_total = 0
    if stats.medium_drills_total is None:
        stats.medium_drills_total = 0
    if stats.hard_drills_total is None:
        stats.hard_drills_total = 0
    if stats.easy_drills_correct is None:
        stats.easy_drills_correct = 0
    if stats.medium_drills_correct is None:
        stats.medium_drills_correct = 0
    if stats.hard_drills_correct is None:
        stats.hard_drills_correct = 0
    
    # Update statistics by difficulty
    if attempt.difficulty_rating:
        if attempt.difficulty_rating <= 2:  # Easy
            stats.easy_drills_total += 1
            if attempt.is_correct:
                stats.easy_drills_correct += 1
        elif attempt.difficulty_rating <= 3:  # Medium
            stats.medium_drills_total += 1
            if attempt.is_correct:
                stats.medium_drills_correct += 1
        else:  # Hard
            stats.hard_drills_total += 1
            if attempt.is_correct:
                stats.hard_drills_correct += 1
    
    stats.last_updated = datetime.utcnow()
    db.session.commit()
    
    return stats


def get_player_statistics(player_id):
    """Gets comprehensive compiled player statistics with advanced metrics."""
    stats = PlayerStats.query.filter_by(player_id=player_id).first()
    
    if not stats:
        return None
    
    # Calculate advanced performance metrics
    effectiveness_trend = calculate_effectiveness_trend(player_id)
    consistency_score = calculate_consistency_score(player_id)
    learning_velocity = calculate_learning_velocity(player_id)
    
    # Calculate action distribution percentages
    total_actions = sum([stats.fold_count or 0, stats.call_count or 0, 
                        stats.raise_count or 0, stats.check_count or 0])
    
    result = {
        'total_drills': stats.total_drills,
        'accuracy_rate': round(stats.accuracy_rate, 1),
        'correct_actions': stats.correct_actions,
        'avg_time_per_decision': round(stats.avg_time_per_decision, 1),
        'drills_since_last_analysis': stats.drills_since_last_analysis,
        
        # Action distribution with percentages
        'action_distribution': {
            'fold': stats.fold_count or 0,
            'call': stats.call_count or 0, 
            'raise': stats.raise_count or 0,
            'check': stats.check_count or 0,
            'fold_pct': round((stats.fold_count or 0) / max(total_actions, 1) * 100, 1),
            'call_pct': round((stats.call_count or 0) / max(total_actions, 1) * 100, 1),
            'raise_pct': round((stats.raise_count or 0) / max(total_actions, 1) * 100, 1),
            'check_pct': round((stats.check_count or 0) / max(total_actions, 1) * 100, 1)
        },
        
        # Accuracy by difficulty with sample sizes
        'difficulty_accuracy': {
            'easy': round((stats.easy_drills_correct or 0) / max(stats.easy_drills_total or 1, 1) * 100, 1),
            'medium': round((stats.medium_drills_correct or 0) / max(stats.medium_drills_total or 1, 1) * 100, 1),
            'hard': round((stats.hard_drills_correct or 0) / max(stats.hard_drills_total or 1, 1) * 100, 1),
            'easy_total': stats.easy_drills_total or 0,
            'medium_total': stats.medium_drills_total or 0,
            'hard_total': stats.hard_drills_total or 0
        },
        
        # Recent performance (multiple windows)
        'recent_performance': calculate_recent_performance(player_id, 10),
        'very_recent_performance': calculate_recent_performance(player_id, 5),
        
        # Advanced trend analysis
        'improvement_trend': calculate_improvement_trend(player_id),
        'effectiveness_trend': effectiveness_trend,
        'consistency_score': consistency_score,
        'learning_velocity': learning_velocity,
        
        # Time-based insights
        'decision_speed_trend': calculate_decision_speed_trend(player_id),
        
        # Game phase analysis
        'game_phase_stats': calculate_game_phase_statistics(player_id),
        
        # Positional analysis
        'positional_stats': calculate_positional_statistics(player_id),
        
        'last_updated': stats.last_updated
    }
    
    return result


def calculate_recent_performance(player_id, num_drills=10):
    """Calculates performance in the last N drills."""
    recent_attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(num_drills).all()
    
    if not recent_attempts:
        return {'accuracy': 0, 'total': 0}
    
    correct = sum(1 for attempt in recent_attempts if attempt.is_correct)
    total = len(recent_attempts)
    
    return {
        'accuracy': round((correct / total) * 100, 1),
        'total': total,
        'correct': correct,
        'avg_time': round(sum(attempt.time_taken or 0 for attempt in recent_attempts) / total, 1)
    }


def calculate_improvement_trend(player_id, window_size=5):
    """Calculates improvement trend by comparing drill windows."""
    attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(window_size * 2).all()
    
    if len(attempts) < window_size * 2:
        return 'insufficient_data'
    
    # Last 5 drills
    recent = attempts[:window_size]
    recent_accuracy = sum(1 for attempt in recent if attempt.is_correct) / len(recent)
    
    # Previous drills
    previous = attempts[window_size:window_size * 2]
    previous_accuracy = sum(1 for attempt in previous if attempt.is_correct) / len(previous)
    
    difference = recent_accuracy - previous_accuracy
    
    if difference > 0.1:  # 10% improvement
        return 'improving'
    elif difference < -0.1:  # 10% declining
        return 'declining'
    else:
        return 'stable'


def should_trigger_analysis(player_id, trigger_interval=8):
    """Determines if it's time to generate an AI analysis."""
    stats = PlayerStats.query.filter_by(player_id=player_id).first()
    
    if not stats:
        return False
    
    return stats.drills_since_last_analysis >= trigger_interval


def create_analysis_prompt(player_id):
    """Creates an enhanced prompt for AI analysis with comprehensive drill data."""
    stats = get_player_statistics(player_id)
    
    if not stats:
        return None
    
    # Get the last 16 attempts with drill context for detailed analysis
    from .models import Drill
    recent_attempts = db.session.query(PlayerAttempt, Drill)\
        .join(Drill, PlayerAttempt.drill_id == Drill.id)\
        .filter(PlayerAttempt.player_id == player_id)\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(16).all()
    
    # Enhanced attempts data with drill context and categorization
    attempts_data = []
    game_phases = {'pre_flop': 0, 'flop': 0, 'turn': 0, 'river': 0}
    position_patterns = {}
    action_effectiveness = {'fold': [], 'call': [], 'raise': [], 'check': []}
    
    for attempt, drill in recent_attempts:
        # Determine game phase based on board cards
        board_cards = drill.board_cards if hasattr(drill, 'board_cards') else []
        if isinstance(board_cards, str):
            try:
                board_cards = json.loads(board_cards) if board_cards else []
            except:
                board_cards = []
        
        if len(board_cards) == 0:
            game_phase = 'pre_flop'
        elif len(board_cards) == 3:
            game_phase = 'flop'
        elif len(board_cards) == 4:
            game_phase = 'turn'
        else:
            game_phase = 'river'
            
        game_phases[game_phase] += 1
        
        # Extract position from scenario
        position = extract_position_from_scenario(drill.scenario)
        position_patterns[position] = position_patterns.get(position, 0) + 1
        
        # Track action effectiveness
        effectiveness = getattr(attempt, 'effectiveness_percentage', 0)
        if attempt.action_type and effectiveness is not None:
            action_effectiveness[attempt.action_type].append(effectiveness)
        
        attempt_data = {
            'drill_id': attempt.drill_id,
            'scenario': drill.scenario,
            'action': attempt.player_action,
            'feedback': attempt.ai_feedback,
            'is_correct': attempt.is_correct,
            'action_type': attempt.action_type,
            'difficulty': attempt.difficulty_rating,
            'time_taken': attempt.time_taken,
            'effectiveness': effectiveness,
            'hand_strength': getattr(attempt, 'hand_strength', None),
            'game_phase': game_phase,
            'position': position,
            'pot_size': getattr(drill, 'pot_size', None),
            'step_number': drill.step_number,
            'timestamp': attempt.timestamp.isoformat()
        }
        attempts_data.append(attempt_data)
    
    # Calculate advanced metrics
    avg_effectiveness_by_action = {}
    for action, values in action_effectiveness.items():
        if values:
            avg_effectiveness_by_action[action] = round(sum(values) / len(values), 1)
    
    # Position analysis
    total_hands = len(attempts_data)
    position_percentages = {pos: round((count / total_hands) * 100, 1) 
                          for pos, count in position_patterns.items() if total_hands > 0}
    
    # Enhanced AI prompt with comprehensive analysis structure
    prompt = f"""
    You are a professional poker coach analyzing a student's progress with comprehensive data.
    
    PLAYER OVERVIEW:
    - Total drills completed: {stats['total_drills']}
    - Overall accuracy: {stats['accuracy_rate']}%
    - Correct actions: {stats['correct_actions']}
    - Average decision time: {stats['avg_time_per_decision']} seconds
    - Learning trend: {stats['improvement_trend']}
    - Drills analyzed: {len(attempts_data)} recent hands
    
    PERFORMANCE BY DIFFICULTY:
    - Easy drills: {stats['difficulty_accuracy']['easy']}% accuracy ({stats['difficulty_accuracy']['easy_total']} attempts)
    - Medium drills: {stats['difficulty_accuracy']['medium']}% accuracy ({stats['difficulty_accuracy']['medium_total']} attempts)
    - Hard drills: {stats['difficulty_accuracy']['hard']}% accuracy ({stats['difficulty_accuracy']['hard_total']} attempts)
    
    ACTION DISTRIBUTION & EFFECTIVENESS:
    - Fold: {stats['action_distribution']['fold']} times ({stats['action_distribution']['fold_pct']}%) - avg: {avg_effectiveness_by_action.get('fold', 'N/A')}% effectiveness
    - Call: {stats['action_distribution']['call']} times ({stats['action_distribution']['call_pct']}%) - avg: {avg_effectiveness_by_action.get('call', 'N/A')}% effectiveness  
    - Raise: {stats['action_distribution']['raise']} times ({stats['action_distribution']['raise_pct']}%) - avg: {avg_effectiveness_by_action.get('raise', 'N/A')}% effectiveness
    - Check: {stats['action_distribution']['check']} times ({stats['action_distribution']['check_pct']}%) - avg: {avg_effectiveness_by_action.get('check', 'N/A')}% effectiveness
    
    GAME PHASE ANALYSIS:
    - Pre-flop decisions: {game_phases['pre_flop']} ({round(game_phases['pre_flop']/max(total_hands,1)*100,1)}%)
    - Flop decisions: {game_phases['flop']} ({round(game_phases['flop']/max(total_hands,1)*100,1)}%)
    - Turn decisions: {game_phases['turn']} ({round(game_phases['turn']/max(total_hands,1)*100,1)}%)
    - River decisions: {game_phases['river']} ({round(game_phases['river']/max(total_hands,1)*100,1)}%)
    
    POSITIONAL PLAY:
    {json.dumps(position_percentages, indent=2)}
    
    RECENT PERFORMANCE ANALYSIS:
    - Last 10 drills: {stats['recent_performance']['accuracy']}% accuracy (avg time: {stats['recent_performance']['avg_time']}s)
    - Last 5 drills: {stats['very_recent_performance']['accuracy']}% accuracy (avg time: {stats['very_recent_performance']['avg_time']}s)
    
    ADVANCED PERFORMANCE METRICS:
    - Effectiveness trend: {stats['effectiveness_trend']}
    - Consistency score: {stats['consistency_score']}/100 (higher = more consistent)
    - Learning velocity: {stats['learning_velocity']}
    - Decision speed trend: {stats['decision_speed_trend']['trend']} (current avg: {stats['decision_speed_trend']['avg_time']}s)
    
    DETAILED DRILL ANALYSIS:
    {json.dumps(attempts_data, indent=2)}
    
    Based on this comprehensive analysis, provide:
    
    1. EXECUTIVE SUMMARY (2-3 paragraphs):
       - Overall assessment of current skill level
       - Key patterns identified in recent play
       - Progress trajectory and learning velocity
    
    2. TECHNICAL STRENGTHS (3-4 specific points):
       - What the player executes well consistently
       - Strong decision-making patterns
       - Good instincts or mathematical understanding shown
    
    3. IMPROVEMENT AREAS (3-4 specific points):
       - Specific weaknesses with examples from recent hands
       - Missed opportunities or suboptimal plays
       - Patterns of mistakes to address
    
    4. STRATEGIC RECOMMENDATIONS (4-5 actionable points):
       - Specific skills to focus on next
       - Study recommendations based on weaknesses
       - Practice suggestions for improvement areas
       - Mental game or decision-making process improvements
    
    5. NEXT STEPS (2-3 concrete actions):
       - Immediate focus areas for next 8-10 drills
       - Specific scenarios to practice
       - Measurable goals to track improvement
    
    Format your response with clear section headers. Be specific with examples from the data when possible. Keep a constructive, encouraging tone while being honest about areas needing work.
    """
    
    return prompt


def extract_position_from_scenario(scenario):
    """Extract poker position from scenario text."""
    scenario_lower = scenario.lower()
    
    # Common position indicators
    position_map = {
        'button': 'BTN',
        'btn': 'BTN', 
        'big blind': 'BB',
        'small blind': 'SB',
        'under the gun': 'UTG',
        'utg': 'UTG',
        'middle position': 'MP',
        'cutoff': 'CO',
        'early position': 'EP',
        'late position': 'LP'
    }
    
    for indicator, position in position_map.items():
        if indicator in scenario_lower:
            return position
    
    # Try to extract from explicit mentions
    if 'mp' in scenario_lower and 'impair' not in scenario_lower:
        return 'MP'
    if 'co' in scenario_lower:
        return 'CO'
    if 'sb' in scenario_lower:
        return 'SB'
    if 'bb' in scenario_lower:
        return 'BB'
    
    return 'Unknown'


def generate_analysis_report(player_id):
    """Generates a complete analysis report using AI."""
    from .ai_services import call_gemini_api
    
    prompt = create_analysis_prompt(player_id)
    if not prompt:
        return None
    
    try:
        analysis_text = call_gemini_api(prompt)
        
        # Crear el reporte
        stats = PlayerStats.query.filter_by(player_id=player_id).first()
        
        report = AnalysisReport(
            player_id=player_id,
            analysis_text=analysis_text,
            drills_analyzed=stats.drills_since_last_analysis,
            accuracy_at_analysis=stats.accuracy_rate
        )
        
        # Resetear el contador de drills analizados
        stats.drills_since_last_analysis = 0
        
        db.session.add(report)
        db.session.commit()
        
        return report
        
    except Exception as e:
        current_app.logger.error(f"Error generating analysis: {e}")
        return None


def get_latest_analysis_report(player_id):
    """Gets the latest analysis report for the player."""
    return AnalysisReport.query.filter_by(player_id=player_id)\
        .order_by(AnalysisReport.analysis_date.desc())\
        .first()


def extract_action_type_from_text(action_text):
    """Extrae el tipo de acción del texto de la acción del jugador."""
    action_lower = action_text.lower()
    
    if any(word in action_lower for word in ['fold', 'retiro', 'me retiro']):
        return 'fold'
    elif any(word in action_lower for word in ['call', 'igualo', 'pago']):
        return 'call'
    elif any(word in action_lower for word in ['raise', 'subo', 'apuesto', 'all-in']):
        return 'raise'
    elif any(word in action_lower for word in ['check', 'paso']):
        return 'check'
    else:
        return None


def extract_bet_size_from_text(action_text):
    """Extrae el tamaño de la apuesta del texto de la acción."""
    import re
    numbers = re.findall(r'\d+', action_text)
    return int(numbers[0]) if numbers else None


def calculate_difficulty_rating(drill):
    """Calcula la dificultad de un drill basado en sus características."""
    difficulty = 1  # Comenzar con dificultad mínima
    
    # Incrementar dificultad basada en el step
    if drill.step_number <= 3:
        difficulty = 1  # Fácil
    elif drill.step_number <= 6:
        difficulty = 2  # Fácil-Medio
    elif drill.step_number <= 10:
        difficulty = 3  # Medio
    elif drill.step_number <= 15:
        difficulty = 4  # Medio-Difícil
    else:
        difficulty = 5  # Difícil
    
    # Ajustar basado en características del board
    board_cards = drill.board_cards
    if len(board_cards) >= 4:  # Turn o River
        difficulty += 1
    
    # Ajustar basado en tamaño del pot
    if drill.pot_size > drill.big_blind * 10:
        difficulty += 1
    
    return min(difficulty, 5)  # Maximum 5


def calculate_effectiveness_trend(player_id, window_size=8):
    """Calculate trend in effectiveness percentage over recent drills."""
    attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .filter(PlayerAttempt.effectiveness_percentage.isnot(None))\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(window_size * 2).all()
    
    if len(attempts) < window_size:
        return 'insufficient_data'
    
    # Recent effectiveness
    recent = attempts[:window_size]
    recent_avg = sum(attempt.effectiveness_percentage for attempt in recent) / len(recent)
    
    # Previous effectiveness
    if len(attempts) >= window_size * 2:
        previous = attempts[window_size:window_size * 2]
        previous_avg = sum(attempt.effectiveness_percentage for attempt in previous) / len(previous)
        
        improvement = recent_avg - previous_avg
        
        if improvement > 5:
            return 'improving'
        elif improvement < -5:
            return 'declining'
        else:
            return 'stable'
    
    return 'insufficient_data'


def calculate_consistency_score(player_id, window_size=10):
    """Calculate consistency score based on effectiveness variance."""
    attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .filter(PlayerAttempt.effectiveness_percentage.isnot(None))\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(window_size).all()
    
    if len(attempts) < 5:
        return 0.0
    
    effectiveness_values = [attempt.effectiveness_percentage for attempt in attempts]
    mean_effectiveness = sum(effectiveness_values) / len(effectiveness_values)
    
    # Calculate variance
    variance = sum((x - mean_effectiveness) ** 2 for x in effectiveness_values) / len(effectiveness_values)
    std_deviation = variance ** 0.5
    
    # Convert to consistency score (lower variance = higher consistency)
    # Scale from 0-100 where 100 is perfect consistency
    consistency_score = max(0, 100 - (std_deviation / 2))
    
    return round(consistency_score, 1)


def calculate_learning_velocity(player_id):
    """Calculate how quickly the player is improving (learning velocity)."""
    attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .filter(PlayerAttempt.effectiveness_percentage.isnot(None))\
        .order_by(PlayerAttempt.timestamp.asc())\
        .limit(30).all()
    
    if len(attempts) < 10:
        return 'insufficient_data'
    
    # Calculate improvement rate over time
    first_quarter = attempts[:len(attempts)//4] if len(attempts) >= 12 else attempts[:3]
    last_quarter = attempts[-len(attempts)//4:] if len(attempts) >= 12 else attempts[-3:]
    
    first_avg = sum(attempt.effectiveness_percentage for attempt in first_quarter) / len(first_quarter)
    last_avg = sum(attempt.effectiveness_percentage for attempt in last_quarter) / len(last_quarter)
    
    improvement_rate = (last_avg - first_avg) / len(attempts) * 10  # Per 10 drills
    
    if improvement_rate > 2:
        return 'fast_learner'
    elif improvement_rate > 0.5:
        return 'steady_learner'
    elif improvement_rate > -0.5:
        return 'stable'
    else:
        return 'struggling'


def calculate_decision_speed_trend(player_id, window_size=8):
    """Analyze trend in decision-making speed."""
    attempts = PlayerAttempt.query.filter_by(player_id=player_id)\
        .filter(PlayerAttempt.time_taken.isnot(None))\
        .order_by(PlayerAttempt.timestamp.desc())\
        .limit(window_size * 2).all()
    
    if len(attempts) < window_size:
        return {'trend': 'insufficient_data', 'avg_time': 0}
    
    # Recent decision times
    recent = attempts[:window_size]
    recent_avg = sum(attempt.time_taken for attempt in recent) / len(recent)
    
    # Previous decision times
    if len(attempts) >= window_size * 2:
        previous = attempts[window_size:window_size * 2]
        previous_avg = sum(attempt.time_taken for attempt in previous) / len(previous)
        
        time_change = recent_avg - previous_avg
        
        if time_change < -2:  # Getting faster by more than 2 seconds
            trend = 'getting_faster'
        elif time_change > 2:  # Getting slower by more than 2 seconds
            trend = 'getting_slower'
        else:
            trend = 'stable'
    else:
        trend = 'insufficient_data'
    
    return {
        'trend': trend,
        'avg_time': round(recent_avg, 1),
        'recent_times': [round(attempt.time_taken, 1) for attempt in recent[:5]]
    }


def determine_correctness_from_feedback(feedback_text):
    """Determines if the action was correct based on AI feedback."""
    feedback_lower = feedback_text.lower()
    
    positive_indicators = [
        'good decision', 'correct', 'excellent', 'perfect',
        'well played', 'appropriate', 'solid', 'accurate',
        'good play', 'right', 'well done', 'suitable',
        'excellent choice', 'good option', 'correct decision',
        'solid play', 'right move', 'well executed'
    ]
    
    negative_indicators = [
        'error', 'incorrect', 'bad', 'problem', 'avoid',
        'better would be', 'should', 'would have been better',
        'not the best', 'suboptimal', 'wrong',
        'bad decision', 'weak play', 'not recommended',
        'consider reviewing', 'could improve', 'not ideal'
    ]
    
    # Give more weight to explicit indicators
    strong_positive = ['excellent', 'perfect', 'correct', 'well played']
    strong_negative = ['error', 'incorrect', 'bad', 'wrong']
    
    positive_score = 0
    negative_score = 0
    
    # Count regular indicators
    for indicator in positive_indicators:
        if indicator in feedback_lower:
            positive_score += 2 if indicator in strong_positive else 1
    
    for indicator in negative_indicators:
        if indicator in feedback_lower:
            negative_score += 2 if indicator in strong_negative else 1
    
    # Determinar resultado con umbral más claro
    if positive_score > negative_score and positive_score >= 2:
        return True
    elif negative_score > positive_score and negative_score >= 2:
        return False
    else:
        return None  # Neutral/incierto


def calculate_game_phase_statistics(player_id):
    """Calculate statistics broken down by game phases."""
    from .models import Drill
    
    attempts_with_drills = db.session.query(PlayerAttempt, Drill)\
        .join(Drill, PlayerAttempt.drill_id == Drill.id)\
        .filter(PlayerAttempt.player_id == player_id)\
        .all()
    
    if not attempts_with_drills:
        return {}
    
    phase_stats = {
        'pre_flop': {'total': 0, 'correct': 0, 'effectiveness': []},
        'flop': {'total': 0, 'correct': 0, 'effectiveness': []},
        'turn': {'total': 0, 'correct': 0, 'effectiveness': []},
        'river': {'total': 0, 'correct': 0, 'effectiveness': []}
    }
    
    for attempt, drill in attempts_with_drills:
        # Determine game phase based on board cards
        board_cards = drill.board_cards_json if hasattr(drill, 'board_cards_json') else '[]'
        try:
            board_cards_list = json.loads(board_cards) if board_cards else []
        except:
            board_cards_list = []
        
        if len(board_cards_list) == 0:
            phase = 'pre_flop'
        elif len(board_cards_list) == 3:
            phase = 'flop'
        elif len(board_cards_list) == 4:
            phase = 'turn'
        else:
            phase = 'river'
        
        phase_stats[phase]['total'] += 1
        if attempt.is_correct:
            phase_stats[phase]['correct'] += 1
        
        if attempt.effectiveness_percentage is not None:
            phase_stats[phase]['effectiveness'].append(attempt.effectiveness_percentage)
    
    # Calculate percentages and averages
    result = {}
    for phase, stats in phase_stats.items():
        if stats['total'] > 0:
            result[phase] = {
                'total_attempts': stats['total'],
                'accuracy': round((stats['correct'] / stats['total']) * 100, 1),
                'avg_effectiveness': round(sum(stats['effectiveness']) / len(stats['effectiveness']), 1) if stats['effectiveness'] else 0,
                'percentage_of_total': round((stats['total'] / len(attempts_with_drills)) * 100, 1)
            }
        else:
            result[phase] = {
                'total_attempts': 0,
                'accuracy': 0,
                'avg_effectiveness': 0,
                'percentage_of_total': 0
            }
    
    return result


def calculate_positional_statistics(player_id):
    """Calculate statistics broken down by player position."""
    from .models import Drill
    
    attempts_with_drills = db.session.query(PlayerAttempt, Drill)\
        .join(Drill, PlayerAttempt.drill_id == Drill.id)\
        .filter(PlayerAttempt.player_id == player_id)\
        .all()
    
    if not attempts_with_drills:
        return {}
    
    position_stats = {}
    
    for attempt, drill in attempts_with_drills:
        # Extract position from scenario
        position = extract_position_from_scenario(drill.scenario)
        
        if position not in position_stats:
            position_stats[position] = {
                'total': 0, 
                'correct': 0, 
                'effectiveness': [],
                'actions': {'fold': 0, 'call': 0, 'raise': 0, 'check': 0}
            }
        
        position_stats[position]['total'] += 1
        if attempt.is_correct:
            position_stats[position]['correct'] += 1
        
        if attempt.effectiveness_percentage is not None:
            position_stats[position]['effectiveness'].append(attempt.effectiveness_percentage)
        
        # Track actions by position
        if attempt.action_type:
            if attempt.action_type in position_stats[position]['actions']:
                position_stats[position]['actions'][attempt.action_type] += 1
    
    # Calculate percentages and averages, only include positions with meaningful data
    result = {}
    total_attempts = len(attempts_with_drills)
    
    for position, stats in position_stats.items():
        if stats['total'] >= 3 and position != 'Unknown':  # Only show positions with at least 3 attempts
            result[position] = {
                'total_attempts': stats['total'],
                'accuracy': round((stats['correct'] / stats['total']) * 100, 1),
                'avg_effectiveness': round(sum(stats['effectiveness']) / len(stats['effectiveness']), 1) if stats['effectiveness'] else 0,
                'percentage_of_total': round((stats['total'] / total_attempts) * 100, 1),
                'most_common_action': max(stats['actions'], key=stats['actions'].get) if any(stats['actions'].values()) else 'N/A',
                'action_counts': stats['actions']
            }
    
    return result