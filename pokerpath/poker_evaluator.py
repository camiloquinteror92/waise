"""
Advanced Mathematical Poker Action Evaluator.
Calculates objective action effectiveness based on game theory optimal principles,
equity calculations, and comprehensive contextual analysis.
"""
import json
import math
from typing import List, Dict, Optional, Tuple
from collections import Counter


class PokerHandEvaluator:
    """Advanced poker hand evaluator with GTO-based strength assessment."""
    
    HAND_RANKINGS = {
        'high_card': 1,
        'pair': 2, 
        'two_pair': 3,
        'three_kind': 4,
        'straight': 5,
        'flush': 6,
        'full_house': 7,
        'four_kind': 8,
        'straight_flush': 9,
        'royal_flush': 10
    }
    
    CARD_VALUES = {
        '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8,
        '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
    }
    
    # Enhanced preflop hand strength matrix based on position and GTO principles
    PREFLOP_STRENGTH_MATRIX = {
        # Pairs
        ('A', 'A'): {'utg': 98, 'mp': 98, 'co': 98, 'btn': 98, 'sb': 98, 'bb': 98},
        ('K', 'K'): {'utg': 95, 'mp': 95, 'co': 95, 'btn': 95, 'sb': 95, 'bb': 95},
        ('Q', 'Q'): {'utg': 92, 'mp': 92, 'co': 92, 'btn': 92, 'sb': 92, 'bb': 92},
        ('J', 'J'): {'utg': 88, 'mp': 88, 'co': 88, 'btn': 88, 'sb': 88, 'bb': 88},
        ('10', '10'): {'utg': 82, 'mp': 84, 'co': 85, 'btn': 85, 'sb': 84, 'bb': 82},
        ('9', '9'): {'utg': 75, 'mp': 78, 'co': 80, 'btn': 82, 'sb': 80, 'bb': 76},
        
        # Premium suited hands
        ('A', 'K', True): {'utg': 85, 'mp': 87, 'co': 89, 'btn': 90, 'sb': 88, 'bb': 85},
        ('A', 'Q', True): {'utg': 78, 'mp': 82, 'co': 85, 'btn': 87, 'sb': 84, 'bb': 80},
        ('A', 'J', True): {'utg': 72, 'mp': 76, 'co': 80, 'btn': 83, 'sb': 79, 'bb': 74},
        ('A', '10', True): {'utg': 68, 'mp': 72, 'co': 76, 'btn': 80, 'sb': 75, 'bb': 70},
        ('K', 'Q', True): {'utg': 70, 'mp': 74, 'co': 78, 'btn': 82, 'sb': 77, 'bb': 72},
        
        # Premium unsuited hands
        ('A', 'K', False): {'utg': 75, 'mp': 78, 'co': 82, 'btn': 85, 'sb': 81, 'bb': 77},
        ('A', 'Q', False): {'utg': 68, 'mp': 72, 'co': 76, 'btn': 80, 'sb': 75, 'bb': 70},
        ('K', 'Q', False): {'utg': 60, 'mp': 65, 'co': 70, 'btn': 75, 'sb': 68, 'bb': 62},
    }
    
    # Board texture classifications
    BOARD_TEXTURES = {
        'very_dry': {'connectivity': 0, 'flush_possible': False, 'straight_possible': False},
        'dry': {'connectivity': 1, 'flush_possible': False, 'straight_possible': True},
        'semi_coordinated': {'connectivity': 2, 'flush_possible': True, 'straight_possible': True},
        'coordinated': {'connectivity': 3, 'flush_possible': True, 'straight_possible': True},
        'very_coordinated': {'connectivity': 4, 'flush_possible': True, 'straight_possible': True}
    }
    
    @classmethod
    def evaluate_hand_strength(cls, hero_cards, board_cards=[], position='btn'):
        """
        Advanced hand strength evaluation with position awareness and board texture analysis.
        
        Args:
            hero_cards: List of 2 hero cards [{'rank': 'A', 'suit': 'spades'}, ...]
            board_cards: List of board cards (0-5)
            position: Player position ('utg', 'mp', 'co', 'btn', 'sb', 'bb')
            
        Returns:
            float: Hand strength 0-100
        """
        if not hero_cards or len(hero_cards) != 2:
            return 20  # Very weak hand by default
        
        # Pre-flop evaluation with position awareness
        if not board_cards:
            return cls._evaluate_preflop_strength_advanced(hero_cards, position)
        
        # Post-flop evaluation with board texture analysis
        return cls._evaluate_postflop_strength_advanced(hero_cards, board_cards)
    
    @classmethod
    def _evaluate_preflop_strength_advanced(cls, hero_cards, position='btn'):
        """Advanced preflop evaluation using GTO-based strength matrix."""
        card1, card2 = hero_cards
        rank1 = card1['rank']
        rank2 = card2['rank']
        suited = card1['suit'] == card2['suit']
        
        # Normalize position
        position = position.lower()
        if position not in ['utg', 'mp', 'co', 'btn', 'sb', 'bb']:
            position = 'btn'  # Default to button
            
        # Create hand key for matrix lookup
        if rank1 == rank2:  # Pocket pair
            hand_key = (rank1, rank1)
        else:
            # Order by card value for consistency
            val1 = cls.CARD_VALUES.get(rank1, 2)
            val2 = cls.CARD_VALUES.get(rank2, 2)
            if val1 > val2:
                hand_key = (rank1, rank2, suited)
            else:
                hand_key = (rank2, rank1, suited)
        
        # Look up in strength matrix
        if hand_key in cls.PREFLOP_STRENGTH_MATRIX:
            return cls.PREFLOP_STRENGTH_MATRIX[hand_key].get(position, 50)
        
        # Fallback to basic evaluation for hands not in matrix
        return cls._evaluate_preflop_strength_basic(hero_cards)
    
    @classmethod
    def _evaluate_preflop_strength_basic(cls, hero_cards):
        """Fallback basic preflop evaluation for hands not in advanced matrix."""
        card1, card2 = hero_cards
        val1 = cls.CARD_VALUES.get(card1['rank'], 2)
        val2 = cls.CARD_VALUES.get(card2['rank'], 2)
        
        # Pocket pairs
        if val1 == val2:
            if val1 >= 13:  # AA, KK
                return 95
            elif val1 >= 11:  # QQ, JJ
                return 85
            elif val1 >= 8:  # 88-TT
                return 75
            elif val1 >= 5:  # 55-77
                return 60
            else:  # 22-44
                return 45
        
        # Suited/unsuited bonus
        suited = card1['suit'] == card2['suit']
        suited_bonus = 8 if suited else 0
        
        # Connected bonus
        gap = abs(val1 - val2)
        connected_bonus = max(0, 6 - gap) if gap <= 4 else 0
        
        # High card evaluation
        high_val = max(val1, val2)
        low_val = min(val1, val2)
        
        if high_val == 14:  # Ace high
            base = 45 + (low_val - 2) * 3
        elif high_val >= 11:  # Face cards
            base = 35 + (high_val - 11) * 5 + (low_val - 2) * 2
        else:  # Low cards
            base = 25 + (high_val - 2) * 2
            
        return min(85, base + suited_bonus + connected_bonus)
    
    @classmethod  
    def _evaluate_postflop_strength_advanced(cls, hero_cards, board_cards):
        """Advanced postflop evaluation with board texture and equity considerations."""
        all_cards = hero_cards + board_cards
        
        # Basic made hand evaluation
        made_hand_strength = cls._evaluate_made_hand_strength(all_cards, hero_cards)
        
        # Board texture analysis
        board_texture = cls._analyze_board_texture(board_cards)
        texture_adjustment = cls._get_texture_adjustment(made_hand_strength, board_texture)
        
        # Drawing potential
        drawing_strength = cls._evaluate_drawing_potential(hero_cards, board_cards)
        
        # Combine evaluations
        total_strength = made_hand_strength + texture_adjustment + drawing_strength
        
        # Ensure within bounds
        return max(15, min(95, total_strength))
    
    @classmethod
    def _analyze_board_texture(cls, board_cards):
        """Analyze board texture for coordinated draws and threats."""
        if len(board_cards) < 3:
            return {'type': 'preflop', 'connectivity': 0, 'flush_draw': False, 'straight_draw': False}
            
        ranks = [cls.CARD_VALUES.get(card['rank'], 2) for card in board_cards]
        suits = [card['suit'] for card in board_cards]
        
        # Flush possibilities
        suit_counts = Counter(suits)
        max_suited = max(suit_counts.values()) if suit_counts else 0
        flush_draw = max_suited >= 2
        flush_possible = max_suited >= 3
        
        # Straight possibilities  
        ranks_set = set(ranks)
        connectivity_score = cls._calculate_connectivity(ranks)
        
        # Determine texture type
        if connectivity_score >= 4 and flush_possible:
            texture_type = 'very_coordinated'
        elif connectivity_score >= 3 or flush_draw:
            texture_type = 'coordinated' 
        elif connectivity_score >= 2:
            texture_type = 'semi_coordinated'
        elif connectivity_score >= 1:
            texture_type = 'dry'
        else:
            texture_type = 'very_dry'
            
        return {
            'type': texture_type,
            'connectivity': connectivity_score,
            'flush_draw': flush_draw,
            'flush_possible': flush_possible,
            'straight_draw': connectivity_score >= 2,
            'max_suited': max_suited,
            'paired_board': len(ranks) != len(ranks_set)
        }
    
    @classmethod
    def _calculate_connectivity(cls, ranks):
        """Calculate how connected the board ranks are."""
        if len(ranks) < 3:
            return 0
            
        sorted_ranks = sorted(set(ranks))
        connectivity = 0
        
        # Check for consecutive cards
        for i in range(len(sorted_ranks) - 1):
            if sorted_ranks[i+1] - sorted_ranks[i] == 1:
                connectivity += 2
            elif sorted_ranks[i+1] - sorted_ranks[i] == 2:
                connectivity += 1
                
        # Special case for wheel (A-2-3-4-5)
        if 14 in sorted_ranks and 2 in sorted_ranks:
            low_ranks = [r for r in sorted_ranks if r <= 5]
            if len(low_ranks) >= 3:
                connectivity += 2
                
        return min(connectivity, 5)
    
    @classmethod
    def _evaluate_made_hand_strength(cls, all_cards, hero_cards):
        """Evaluate current made hand strength."""
        if len(all_cards) < 5:
            return 35  # Insufficient cards for full evaluation
            
        # Basic hand ranking evaluation
        ranks = [cls.CARD_VALUES.get(card['rank'], 2) for card in all_cards]
        suits = [card['suit'] for card in all_cards]
        hero_ranks = [cls.CARD_VALUES.get(card['rank'], 2) for card in hero_cards]
        
        rank_counts = Counter(ranks)
        suit_counts = Counter(suits)
        
        # Check for made hands (simplified)
        max_rank_count = max(rank_counts.values()) if rank_counts else 1
        
        if max_rank_count >= 4:  # Four of a kind
            return 95
        elif max_rank_count >= 3:  # Three of a kind or full house
            if len([c for c in rank_counts.values() if c >= 2]) >= 2:
                return 90  # Full house
            else:
                return 75  # Three of a kind
        elif max_rank_count >= 2:  # Pair or two pair
            pairs = [rank for rank, count in rank_counts.items() if count >= 2]
            if len(pairs) >= 2:
                return 70  # Two pair
            else:
                pair_rank = pairs[0]
                if pair_rank in hero_ranks:
                    if pair_rank >= 11:  # High pair
                        return 68
                    else:  # Medium/low pair
                        return 58
                else:  # Board pair
                    return 45
        
        # High card evaluation
        hero_high = max(hero_ranks)
        if hero_high >= 13:  # Ace or King high
            return 42
        elif hero_high >= 11:  # Queen or Jack high
            return 38
        else:
            return 32
    
    @classmethod
    def _evaluate_drawing_potential(cls, hero_cards, board_cards):
        """Evaluate drawing potential (flush draws, straight draws, etc.)."""
        if len(board_cards) < 3:
            return 0
            
        drawing_value = 0
        all_cards = hero_cards + board_cards
        
        # Flush draw potential
        hero_suits = [card['suit'] for card in hero_cards]
        board_suits = [card['suit'] for card in board_cards]
        
        for suit in set(hero_suits):
            total_suited = hero_suits.count(suit) + board_suits.count(suit)
            if total_suited == 4:  # Flush draw
                drawing_value += 12
            elif total_suited == 3:  # Backdoor flush draw
                drawing_value += 3
                
        # Straight draw potential (simplified)
        all_ranks = [cls.CARD_VALUES.get(card['rank'], 2) for card in all_cards]
        unique_ranks = sorted(set(all_ranks))
        
        # Check for open-ended straight draws
        for i in range(len(unique_ranks) - 2):
            consecutive = 1
            for j in range(i + 1, len(unique_ranks)):
                if unique_ranks[j] == unique_ranks[j-1] + 1:
                    consecutive += 1
                else:
                    break
            if consecutive >= 3:
                drawing_value += 8
                
        return min(drawing_value, 20)
    
    @classmethod
    def _get_texture_adjustment(cls, made_hand_strength, board_texture):
        """Adjust hand strength based on board texture."""
        if board_texture['type'] == 'very_coordinated':
            # Very dangerous board - reduce strength of marginal hands
            if made_hand_strength < 60:
                return -8
            else:
                return -3
        elif board_texture['type'] == 'coordinated':
            if made_hand_strength < 55:
                return -5
            else:
                return -2
        elif board_texture['type'] == 'very_dry':
            # Very safe board - boost strength of decent hands
            if made_hand_strength >= 45:
                return 5
            else:
                return 2
        else:
            return 0
    


class PokerActionEvaluator:
    """Advanced poker action evaluator based on game theory optimal principles."""
    
    # GTO-based fold thresholds by position (minimum hand strength to continue)
    FOLD_THRESHOLDS = {
        'utg': {'vs_raise': 65, 'vs_3bet': 75},
        'mp': {'vs_raise': 60, 'vs_3bet': 72},
        'co': {'vs_raise': 55, 'vs_3bet': 68},
        'btn': {'vs_raise': 45, 'vs_3bet': 62},
        'sb': {'vs_raise': 50, 'vs_3bet': 65},
        'bb': {'vs_raise': 40, 'vs_3bet': 60}
    }
    
    # Value betting thresholds 
    VALUE_BET_THRESHOLDS = {
        'strong': 75,    # Clear value bet
        'medium': 60,    # Thin value bet
        'marginal': 45   # Bluff/protection bet
    }
    
    @classmethod
    def evaluate_action_effectiveness(cls, scenario_data, action_data, hand_strength, board_texture=None):
        """
        Advanced action effectiveness calculation using GTO principles and contextual analysis.
        
        Args:
            scenario_data: Drill information (pot, stacks, position, etc.)
            action_data: Player action (type, size)
            hand_strength: Hand strength (0-100) from advanced evaluator
            board_texture: Board texture analysis dict
        
        Returns:
            float: Effectiveness percentage (0-100)
        """
        # Extract scenario parameters
        pot_size = scenario_data.get('pot_size', 3)
        call_amount = scenario_data.get('call_amount', 0)
        can_check = scenario_data.get('can_check', False)
        hero_stack = scenario_data.get('hero_stack', 200)
        position = cls._infer_position_strength(scenario_data)
        
        action_type = action_data.get('action_type', '').lower()
        action_size = action_data.get('action_size', 0)
        
        # Core GTO-based evaluation
        gto_effectiveness = cls._calculate_gto_effectiveness(
            action_type, hand_strength, position, pot_size, call_amount, can_check
        )
        
        # Advanced contextual adjustments
        adjustments = cls._calculate_advanced_adjustments(
            action_type, action_size, hand_strength, pot_size, hero_stack, 
            position, board_texture
        )
        
        # Expected value considerations
        ev_adjustment = cls._calculate_ev_adjustment(
            action_type, hand_strength, pot_size, call_amount, action_size
        )
        
        # Combine all factors
        final_effectiveness = gto_effectiveness + sum(adjustments.values()) + ev_adjustment
        
        # Ensure bounds and add robustness
        return max(5, min(98, final_effectiveness))
    
    @classmethod
    def _calculate_gto_effectiveness(cls, action_type, hand_strength, position, pot_size, call_amount, can_check):
        """Calculate GTO-based action effectiveness."""
        
        if action_type == 'fold':
            # Fold effectiveness based on hand strength and position
            fold_threshold = cls.FOLD_THRESHOLDS.get(position, {}).get('vs_raise', 55)
            if hand_strength <= fold_threshold - 20:
                return 85  # Excellent fold with trash
            elif hand_strength <= fold_threshold - 10:
                return 75  # Good fold with weak hands
            elif hand_strength <= fold_threshold:
                return 60  # Reasonable fold at threshold
            elif hand_strength <= fold_threshold + 10:
                return 40  # Questionable fold with decent hands
            else:
                return 15  # Bad fold with strong hands
                
        elif action_type == 'check':
            if can_check:
                if hand_strength <= 35:
                    return 75  # Good check with weak hands
                elif hand_strength <= 50:
                    return 65  # Reasonable check with marginal hands
                elif hand_strength <= 70:
                    return 45  # Passive with decent hands
                else:
                    return 25  # Missing value with strong hands
            else:
                return 10  # Can't check when facing bet
                
        elif action_type == 'call':
            if call_amount == 0:
                return 15  # Nothing to call
            
            # Pot odds calculation
            pot_odds = call_amount / (pot_size + call_amount)
            implied_odds_adjustment = 5 if hand_strength >= 45 else 0
            
            # Hand strength vs pot odds
            if hand_strength >= 75:
                return 80  # Strong hands can call wide
            elif hand_strength >= 60:
                return 70  # Good hands call most spots
            elif hand_strength >= 45:
                # Marginal hands need good pot odds
                if pot_odds <= 0.25:  # Getting 3:1 or better
                    return 65
                elif pot_odds <= 0.35:  # Getting 2:1
                    return 50
                else:
                    return 35
            else:
                # Weak hands need excellent pot odds
                if pot_odds <= 0.2:  # Getting 4:1 or better
                    return 40
                else:
                    return 20
                    
        elif action_type == 'raise':
            # Different raise ranges based on hand strength
            if hand_strength >= cls.VALUE_BET_THRESHOLDS['strong']:
                return 85  # Value betting with strong hands
            elif hand_strength >= cls.VALUE_BET_THRESHOLDS['medium']:
                return 75  # Thin value betting
            elif hand_strength >= cls.VALUE_BET_THRESHOLDS['marginal']:
                return 55  # Marginal value/protection
            elif hand_strength >= 25:
                return 45  # Bluffing with some equity
            else:
                return 30  # Pure bluff (can be good in right spots)
                
        return 50  # Default neutral
        
    @classmethod
    def _calculate_advanced_adjustments(cls, action_type, action_size, hand_strength, 
                                       pot_size, hero_stack, position, board_texture):
        """Calculate advanced contextual adjustments."""
        adjustments = {}
        
        # Position adjustments
        adjustments['position'] = cls._advanced_position_adjustment(
            action_type, position, hand_strength
        )
        
        # Sizing adjustments (more sophisticated)
        adjustments['sizing'] = cls._advanced_sizing_adjustment(
            action_type, action_size, pot_size, hand_strength, board_texture
        )
        
        # Stack depth adjustments
        adjustments['stack_depth'] = cls._advanced_stack_adjustment(
            action_type, hero_stack, pot_size, hand_strength
        )
        
        # Board texture adjustments
        if board_texture:
            adjustments['board_texture'] = cls._board_texture_adjustment(
                action_type, hand_strength, board_texture
            )
        else:
            adjustments['board_texture'] = 0
            
        return adjustments
    
    @classmethod
    def _calculate_ev_adjustment(cls, action_type, hand_strength, pot_size, call_amount, action_size):
        """Calculate expected value adjustments."""
        if action_type == 'call' and call_amount > 0:
            # Simplified EV calculation
            win_probability = hand_strength / 100.0
            total_pot_if_win = pot_size + call_amount
            ev = (win_probability * total_pot_if_win) - call_amount
            
            # Convert EV to adjustment (-10 to +10)
            ev_ratio = ev / pot_size
            return max(-10, min(10, ev_ratio * 20))
            
        elif action_type == 'raise' and action_size > 0:
            # Fold equity considerations
            fold_equity = max(0, (70 - hand_strength) / 100.0) * 0.3  # Simplified
            immediate_win = fold_equity * pot_size
            
            # Adjustment based on fold equity
            if immediate_win > action_size * 0.3:
                return 8  # Good bluff spot
            elif immediate_win > action_size * 0.15:
                return 3  # Marginal bluff
            else:
                return 0
                
        return 0
    
    @classmethod
    def _advanced_position_adjustment(cls, action_type, position, hand_strength):
        """Advanced position-based adjustments."""
        position_strength = cls._get_position_strength_score(position)
        
        if action_type == 'raise':
            # Can raise wider from later positions
            if position_strength >= 4:  # BTN, CO
                return 8 if hand_strength >= 40 else 5
            elif position_strength >= 2:  # MP
                return 3 if hand_strength >= 55 else -2
            else:  # Early position
                return -5 if hand_strength < 65 else 2
                
        elif action_type == 'call':
            # Better pot odds and position for calls
            if position_strength >= 4:
                return 5
            elif position_strength <= 1:
                return -3
                
        return 0
    
    @classmethod
    def _advanced_sizing_adjustment(cls, action_type, action_size, pot_size, hand_strength, board_texture):
        """Advanced bet sizing adjustments."""
        if action_type != 'raise' or action_size == 0:
            return 0
            
        bet_ratio = action_size / pot_size
        
        # Adjust based on hand strength and board texture
        if hand_strength >= 75:  # Strong hands
            if 0.6 <= bet_ratio <= 1.2:  # Standard value sizing
                return 8
            elif 0.4 <= bet_ratio <= 1.5:  # Reasonable sizing
                return 3
            else:
                return -5  # Poor sizing
                
        elif hand_strength >= 45:  # Medium hands
            if 0.5 <= bet_ratio <= 0.8:  # Smaller sizing for protection
                return 5
            elif bet_ratio >= 1.0:  # Too big for medium hands
                return -8
            else:
                return 0
                
        else:  # Bluffs
            if board_texture and board_texture.get('type') == 'very_coordinated':
                # Bigger bluffs on scary boards
                if 0.8 <= bet_ratio <= 1.5:
                    return 6
                else:
                    return -3
            else:
                # Standard bluff sizing
                if 0.6 <= bet_ratio <= 1.0:
                    return 4
                else:
                    return -2
                    
        return 0
    
    @classmethod
    def _advanced_stack_adjustment(cls, action_type, hero_stack, pot_size, hand_strength):
        """Advanced stack depth considerations."""
        spr = hero_stack / pot_size  # Stack-to-pot ratio
        
        if spr <= 3:  # Short stack
            if action_type == 'fold' and hand_strength >= 45:
                return -8  # Don't fold decent hands short
            elif action_type == 'raise' and hand_strength >= 60:
                return 5  # Aggressive with good hands when short
                
        elif spr >= 15:  # Deep stack
            if action_type == 'call' and hand_strength <= 50:
                return -5  # Avoid marginal spots deep
            elif action_type == 'raise' and hand_strength >= 70:
                return 3  # Can value bet thinner deep
                
        return 0
    
    @classmethod
    def _board_texture_adjustment(cls, action_type, hand_strength, board_texture):
        """Adjust for board texture considerations."""
        texture_type = board_texture.get('type', 'dry')
        
        if action_type == 'bet' or action_type == 'raise':
            if texture_type == 'very_coordinated':
                # Harder to bluff on coordinated boards
                if hand_strength <= 40:
                    return -8
                # But good hands should bet for protection
                elif hand_strength >= 65:
                    return 5
                    
            elif texture_type == 'very_dry':
                # Easier to bluff on dry boards
                if hand_strength <= 35:
                    return 5
                # But don't need as much protection
                elif hand_strength >= 70:
                    return -2
                    
        elif action_type == 'call':
            if texture_type == 'very_coordinated':
                # Need stronger hands to call on dangerous boards
                if hand_strength <= 55:
                    return -8
                else:
                    return 0
                    
        return 0
    
    @classmethod
    def _get_position_strength_score(cls, position):
        """Get numerical position strength (1=worst, 6=best)."""
        position_scores = {
            'utg': 1, 'early': 1,
            'mp': 2, 'middle': 2, 
            'co': 4,
            'btn': 6, 'late': 6,
            'sb': 2,
            'bb': 3, 'blind': 3
        }
        return position_scores.get(position, 3)
    
    @classmethod
    def _infer_position_strength(cls, scenario_data):
        """Infer position from scenario text with improved detection."""
        scenario_text = scenario_data.get('scenario', '').lower()
        
        # English position detection
        if any(word in scenario_text for word in ['button', 'btn']):
            return 'btn'
        elif any(word in scenario_text for word in ['big blind', 'bb']):
            return 'bb'
        elif any(word in scenario_text for word in ['small blind', 'sb']):
            return 'sb'
        elif any(word in scenario_text for word in ['cutoff', 'co']):
            return 'co'
        elif any(word in scenario_text for word in ['middle position', 'mp']):
            return 'mp'
        elif any(word in scenario_text for word in ['under the gun', 'utg']):
            return 'utg'
        elif any(word in scenario_text for word in ['early position']):
            return 'utg'
        elif any(word in scenario_text for word in ['late position']):
            return 'co'
            
        # Spanish position detection (legacy support)
        elif any(word in scenario_text for word in ['botón']):
            return 'btn'
        elif any(word in scenario_text for word in ['ciega grande']):
            return 'bb'
        elif any(word in scenario_text for word in ['ciega pequeña']):
            return 'sb'
        elif any(word in scenario_text for word in ['posición media']):
            return 'mp'
            
        return 'btn'  # Default to button (most common in training)
    


def evaluate_poker_action(drill, player_action):
    """
    Advanced poker action evaluation using GTO principles and comprehensive analysis.
    
    Args:
        drill: Drill object with scenario information
        player_action: Player action text
        
    Returns:
        dict: {
            'effectiveness_percentage': float (0-100),
            'hand_strength': float (0-100),
            'action_analysis': dict with detailed breakdown
        }
    """
    # Extract drill data
    scenario_data = {
        'scenario': drill.scenario,
        'pot_size': drill.pot_size or 3,
        'call_amount': drill.call_amount or 0,
        'can_check': drill.can_check or False,
        'hero_stack': drill.hero_stack or 200,
        'min_raise': drill.min_raise or 4
    }
    
    # Infer position for advanced evaluation
    position = PokerActionEvaluator._infer_position_strength(scenario_data)
    
    # Extract hero cards with improved handling
    hero_cards = []
    if hasattr(drill, 'hero_cards') and drill.hero_cards:
        if isinstance(drill.hero_cards, str):
            try:
                cards_data = json.loads(drill.hero_cards)
                hero_cards = [{'rank': card.get('rank'), 'suit': card.get('suit')} for card in cards_data]
            except:
                hero_cards = []
        elif hasattr(drill.hero_cards, '__iter__'):
            hero_cards = [{'rank': getattr(card, 'rank', None), 'suit': getattr(card, 'suit', None)} 
                         for card in drill.hero_cards]
    
    # Extract board cards with improved handling
    board_cards = []
    if hasattr(drill, 'board_cards') and drill.board_cards:
        if isinstance(drill.board_cards, str):
            try:
                cards_data = json.loads(drill.board_cards)
                board_cards = [{'rank': card.get('rank'), 'suit': card.get('suit')} for card in cards_data]
            except:
                board_cards = []
        elif hasattr(drill.board_cards, '__iter__'):
            board_cards = [{'rank': getattr(card, 'rank', None), 'suit': getattr(card, 'suit', None)} 
                          for card in drill.board_cards]
    
    # Advanced hand strength evaluation with position awareness
    hand_strength = PokerHandEvaluator.evaluate_hand_strength(hero_cards, board_cards, position)
    
    # Board texture analysis for postflop situations
    board_texture = None
    if board_cards:
        board_texture = PokerHandEvaluator._analyze_board_texture(board_cards)
    
    # Parse player action
    from .stats_services import extract_action_type_from_text, extract_bet_size_from_text
    action_type = extract_action_type_from_text(player_action)
    action_size = extract_bet_size_from_text(player_action)
    
    action_data = {
        'action_type': action_type,
        'action_size': action_size,
        'raw_action': player_action
    }
    
    # Advanced effectiveness calculation
    effectiveness = PokerActionEvaluator.evaluate_action_effectiveness(
        scenario_data, action_data, hand_strength, board_texture
    )
    
    # Comprehensive analysis breakdown
    analysis = {
        'action_type': action_type,
        'action_size': action_size,
        'position': position,
        'hand_strength_category': _categorize_hand_strength(hand_strength),
        'board_texture': board_texture.get('type', 'preflop') if board_texture else 'preflop',
        'pot_odds': (scenario_data['call_amount'] / (scenario_data['pot_size'] + scenario_data['call_amount'])) if scenario_data['call_amount'] > 0 else 0,
        'stack_to_pot_ratio': scenario_data['hero_stack'] / scenario_data['pot_size'],
        'scenario_context': scenario_data,
        'evaluation_factors': {
            'gto_based': True,
            'position_aware': True,
            'board_texture_analyzed': board_texture is not None,
            'ev_calculated': True
        }
    }
    
    return {
        'effectiveness_percentage': round(effectiveness, 1),
        'hand_strength': round(hand_strength, 1),
        'action_analysis': analysis
    }


def _categorize_hand_strength(strength):
    """Categorize hand strength for analysis."""
    if strength >= 80:
        return 'premium'
    elif strength >= 65:
        return 'strong'
    elif strength >= 50:
        return 'medium'
    elif strength >= 35:
        return 'weak'
    else:
        return 'trash'
