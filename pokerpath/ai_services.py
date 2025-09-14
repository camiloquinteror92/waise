import requests
import json
import hashlib
from datetime import datetime, timedelta
from flask import current_app

def call_gemini_api(prompt):
    """Function to call the Gemini API and get a response."""
    api_key = current_app.config['GEMINI_API_KEY']
    api_url = current_app.config['GEMINI_API_URL']
    
    if api_key == "TU_API_KEY_DE_GEMINI":
        return "Error: Please configure your Gemini API Key in the config.py file."

    headers = {"Content-Type": "application/json"}
    data = {"contents": [{"parts": [{"text": prompt}]}]}
    
    try:
        response = requests.post(api_url, headers=headers, data=json.dumps(data), timeout=60)
        response.raise_for_status()
        
        result = response.json()
        
        candidate = result.get("candidates", [{}])[0]
        content = candidate.get("content", {})
        parts = content.get("parts", [{}])
        return parts[0].get("text", "Could not get a valid response from AI.").strip()

    except requests.exceptions.RequestException as e:
        current_app.logger.error(f"Error calling Gemini API: {e}")
        return "Connection error with AI. Please try again later."
    except (KeyError, IndexError) as e:
        current_app.logger.error(f"Error processing Gemini response: {e}")
        current_app.logger.error(f"Response received: {result}")
        return "AI returned an unexpected response."


def generate_poker_drill(step):
    """Generate a new poker drill using AI or predefined drills."""
    
    # Predefined drills for the first steps
    predefined_drills = {
        1: {
            "scenario": "You're on the Button (BTN) with $1/$2 blinds. Everyone folds to you. You have 100 big blinds effective stack.",
            "guideline": "Consider your hand strength and favorable position to decide whether to open or not.",
            "hero_cards": [{"rank": "A", "suit": "spades"}, {"rank": "K", "suit": "hearts"}],
            "board_cards": [],
            "seats": [
                {"position": "UTG", "stack": 180, "is_active": False, "cards_visible": False},
                {"position": "MP", "stack": 220, "is_active": False, "cards_visible": False},
                {"position": "CO", "stack": 150, "is_active": False, "cards_visible": False},
                {"position": "SB", "stack": 90, "is_active": False, "cards_visible": False},
                {"position": "BB", "stack": 200, "is_active": False, "cards_visible": False}
            ],
            "pot_size": 3,
            "small_blind": 1,
            "big_blind": 2,
            "hero_stack": 200,
            "can_check": True,
            "call_amount": 0,
            "min_raise": 4
        },
        2: {
            "scenario": "You're in Middle Position (MP) with $1/$2 blinds. UTG folds, it's your turn.",
            "guideline": "Evaluate if your hand is strong enough to open from middle position.",
            "hero_cards": [{"rank": "Q", "suit": "diamonds"}, {"rank": "Q", "suit": "clubs"}],
            "board_cards": [],
            "seats": [
                {"position": "UTG", "stack": 180, "is_active": False, "cards_visible": False},
                {"position": "CO", "stack": 150, "is_active": False, "cards_visible": False},
                {"position": "BTN", "stack": 200, "is_active": False, "cards_visible": False},
                {"position": "SB", "stack": 90, "is_active": False, "cards_visible": False},
                {"position": "BB", "stack": 200, "is_active": False, "cards_visible": False}
            ],
            "pot_size": 3,
            "small_blind": 1,
            "big_blind": 2,
            "hero_stack": 200,
            "can_check": True,
            "call_amount": 0,
            "min_raise": 4
        },
        3: {
            "scenario": "You're in the Big Blind (BB) with $1/$2 blinds. BTN opens to $6, SB folds.",
            "guideline": "Decide whether to defend your blind considering pot odds and your hand strength.",
            "hero_cards": [{"rank": "J", "suit": "spades"}, {"rank": "10", "suit": "hearts"}],
            "board_cards": [],
            "seats": [
                {"position": "UTG", "stack": 180, "is_active": False, "cards_visible": False},
                {"position": "MP", "stack": 220, "is_active": False, "cards_visible": False},
                {"position": "CO", "stack": 150, "is_active": False, "cards_visible": False},
                {"position": "BTN", "stack": 200, "is_active": True, "cards_visible": True},
                {"position": "SB", "stack": 90, "is_active": False, "cards_visible": False}
            ],
            "pot_size": 9,
            "small_blind": 1,
            "big_blind": 2,
            "hero_stack": 200,
            "can_check": False,
            "call_amount": 4,
            "min_raise": 8
        }
    }
    
    # Si tenemos un drill predefinido, usarlo
    if step in predefined_drills:
        return predefined_drills[step]
    
    # For advanced steps, try using AI
    prompt = f"""
    You are a professional poker coach expert in No-Limit Texas Hold'em.
    Your task is to create a poker 'drill' or exercise for an amateur player who is on step #{step} of their learning.
    The drill should be a specific and concise scenario with structured information for an interactive table.
    The difficulty should increase slightly with each step.

    Response format (JSON only, no additional text):
    {{
      "scenario": "Brief description of the situation and drill context",
      "guideline": "A brief guide on key concepts to consider",
      "hero_cards": [
        {{"rank": "A", "suit": "spades"}},
        {{"rank": "K", "suit": "hearts"}}
      ],
      "board_cards": [
        {{"rank": "Q", "suit": "diamonds"}},
        {{"rank": "J", "suit": "clubs"}},
        {{"rank": "10", "suit": "spades"}}
      ],
      "seats": [
        {{"position": "UTG", "stack": 180, "is_active": false, "cards_visible": true}},
        {{"position": "MP", "stack": 220, "is_active": true, "cards_visible": true}},
        {{"position": "CO", "stack": 150, "is_active": false, "cards_visible": false}},
        {{"position": "SB", "stack": 90, "is_active": false, "cards_visible": false}},
        {{"position": "BB", "stack": 200, "is_active": false, "cards_visible": false}}
      ],
      "pot_size": 15,
      "small_blind": 1,
      "big_blind": 2,
      "hero_stack": 200,
      "can_check": false,
      "call_amount": 4,
      "min_raise": 8
    }}

    Important rules:
    - hero_cards: ALWAYS include exactly 2 hero cards
    - board_cards: For pre-flop use [], for flop use 3 cards, for turn use 4, for river use 5
    - seats: Include 3-5 opponents with realistic information, mark is_active=true for who has the turn before you
    - Realistic values for stacks (50-300 big blinds), pot_size must be consistent with action
    - can_check: true only if there are no bets to call
    - call_amount: amount the hero must call, 0 if none
    - min_raise: minimum amount to raise, usually double the last bet
    
    For step #{step}, vary the complexity:
    - Steps 1-3: Simple pre-flop situations
    - Steps 4-6: Flop with draws and made hands
    - Steps 7-9: Turn with pot odds decisions
    - Steps 10+: River with range reading and bluffs
    """
    
    try:
        response_text = call_gemini_api(prompt)
        clean_response = response_text.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_response)
        return data
    except (json.JSONDecodeError, KeyError) as e:
        current_app.logger.error(f"Error decoding AI JSON response: {e}")
        # Use fallback drill
        return predefined_drills.get(1, {
            "scenario": "AI Error: Could not generate a valid scenario.",
            "guideline": "Try reloading.",
            "hero_cards": [{"rank": "A", "suit": "spades"}, {"rank": "K", "suit": "hearts"}],
            "board_cards": [],
            "seats": [{"position": "BB", "stack": 200, "is_active": True, "cards_visible": True}],
            "pot_size": 3,
            "small_blind": 1,
            "big_blind": 2,
            "hero_stack": 200,
            "can_check": True,
            "call_amount": 0,
            "min_raise": 4
        })

def generate_response_hash(scenario, player_action):
    """Generate a unique hash for the scenario and action combination."""
    # Normalize text to avoid minor differences
    scenario_clean = scenario.lower().strip()
    action_clean = player_action.lower().strip()
    
    # Create individual hashes
    scenario_hash = hashlib.sha256(scenario_clean.encode('utf-8')).hexdigest()[:16]
    action_hash = hashlib.sha256(action_clean.encode('utf-8')).hexdigest()[:16]
    
    # Combined hash
    combined_text = f"{scenario_clean}|{action_clean}"
    combined_hash = hashlib.sha256(combined_text.encode('utf-8')).hexdigest()[:32]
    
    return scenario_hash, action_hash, combined_hash


def get_cached_response(scenario, player_action):
    """Search if there's a cached response for this combination."""
    from .models import DrillResponse
    
    scenario_hash, action_hash, combined_hash = generate_response_hash(scenario, player_action)
    
    # Search for exact response
    cached_response = DrillResponse.query.filter_by(combined_hash=combined_hash).first()
    
    if cached_response:
        # Update usage statistics
        cached_response.usage_count += 1
        cached_response.last_used = datetime.utcnow()
        
        # Import db here to avoid circular imports
        from .models import db
        db.session.commit()
        
        current_app.logger.info(f"Cache hit: Response reused {cached_response.usage_count} times")
        return cached_response.ai_feedback
    
    return None


def cache_response(scenario, player_action, ai_feedback):
    """Save a new response to cache."""
    from .models import DrillResponse, db
    
    scenario_hash, action_hash, combined_hash = generate_response_hash(scenario, player_action)
    
    # Check if it already exists (just in case)
    existing = DrillResponse.query.filter_by(combined_hash=combined_hash).first()
    if existing:
        return existing
    
    # Create new cache entry
    cached_response = DrillResponse(
        scenario_hash=scenario_hash,
        action_hash=action_hash,
        combined_hash=combined_hash,
        scenario_text=scenario[:500],  # Limit size for storage
        player_action=player_action[:200],
        ai_feedback=ai_feedback
    )
    
    db.session.add(cached_response)
    db.session.commit()
    
    current_app.logger.info("New response saved to cache")
    return cached_response


def analyze_player_action(scenario, player_action, effectiveness_percentage=None, hand_strength=None):
    """Use AI to analyze the user's play, with caching system and mathematical evaluation."""
    
    # 1. Check if there's a cached response
    cached_feedback = get_cached_response(scenario, player_action)
    if cached_feedback:
        return cached_feedback
    
    # 2. If not, generate new response with AI including mathematical evaluation
    effectiveness_context = ""
    if effectiveness_percentage is not None:
        if effectiveness_percentage >= 75:
            effectiveness_context = f"MATHEMATICAL EVALUATION: This play has {effectiveness_percentage:.1f}% effectiveness (EXCELLENT). "
        elif effectiveness_percentage >= 60:
            effectiveness_context = f"MATHEMATICAL EVALUATION: This play has {effectiveness_percentage:.1f}% effectiveness (GOOD). "
        elif effectiveness_percentage >= 40:
            effectiveness_context = f"MATHEMATICAL EVALUATION: This play has {effectiveness_percentage:.1f}% effectiveness (MARGINAL). "
        else:
            effectiveness_context = f"MATHEMATICAL EVALUATION: This play has {effectiveness_percentage:.1f}% effectiveness (POOR). "
    
    hand_context = ""
    if hand_strength is not None:
        if hand_strength >= 80:
            hand_context = f"Your hand strength was {hand_strength:.1f}% (VERY STRONG). "
        elif hand_strength >= 60:
            hand_context = f"Your hand strength was {hand_strength:.1f}% (STRONG). "
        elif hand_strength >= 40:
            hand_context = f"Your hand strength was {hand_strength:.1f}% (MARGINAL). "
        else:
            hand_context = f"Your hand strength was {hand_strength:.1f}% (WEAK). "

    prompt = f"""
    You are a professional poker coach, honest and direct based on mathematics.
    
    {effectiveness_context}{hand_context}
    
    A student faced the following poker scenario:
    ---
    SCENARIO: "{scenario}"
    ---
    The action the student decided to take was:
    ---
    PLAYER ACTION: "{player_action}"
    ---
    
    IMPORTANT: Base your analysis on the mathematical evaluation provided above. If effectiveness is low, be honest and explain why the play was bad. If it's high, reinforce the good decision.
    
    Your analysis should be:
    1. Honest and objective based on mathematical effectiveness
    2. Concise (2-4 sentences)
    3. Focused on fundamental concepts (position, pot odds, hand strength)
    4. Constructive but direct
    5. Written in English
    
    DON'T be excessively positive if the play was mathematically bad. Be honest but educational.

    Provide only the feedback, no greetings or farewells.
    """
    
    feedback = call_gemini_api(prompt)
    
    # 3. Save the response to cache for future use
    if feedback and not feedback.startswith("Error"):
        cache_response(scenario, player_action, feedback)
    
    return feedback


def get_cache_statistics():
    """Get response cache statistics."""
    from .models import DrillResponse
    
    total_responses = DrillResponse.query.count()
    total_reuses = DrillResponse.query.with_entities(
        DrillResponse.usage_count
    ).all()
    
    if total_responses == 0:
        return {
            'total_cached': 0,
            'total_reuses': 0,
            'avg_reuses': 0,
            'cache_efficiency': 0
        }
    
    total_usage = sum(usage[0] for usage in total_reuses)
    total_reuse_count = sum(usage[0] - 1 for usage in total_reuses)  # -1 because first use is not reuse
    avg_reuses = total_reuse_count / total_responses if total_responses > 0 else 0
    
    # Cache efficiency: percentage of calls that avoided going to AI
    cache_efficiency = (total_reuse_count / total_usage * 100) if total_usage > 0 else 0
    
    return {
        'total_cached': total_responses,
        'total_reuses': total_reuse_count,
        'avg_reuses': round(avg_reuses, 1),
        'cache_efficiency': round(cache_efficiency, 1)
    }


def cleanup_old_cache(days_old=30):
    """Clean up cache responses that haven't been used in X days."""
    from .models import DrillResponse, db
    
    cutoff_date = datetime.utcnow() - timedelta(days=days_old)
    
    old_responses = DrillResponse.query.filter(
        DrillResponse.last_used < cutoff_date,
        DrillResponse.usage_count == 1  # Only delete responses used once
    ).all()
    
    count = len(old_responses)
    for response in old_responses:
        db.session.delete(response)
    
    db.session.commit()
    
    current_app.logger.info(f"Cache cleanup: Deleted {count} old responses")
    return count
