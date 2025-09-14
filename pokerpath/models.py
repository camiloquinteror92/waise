from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

# Se crea una instancia de SQLAlchemy sin asociarla a ninguna aplicación todavía.
# La vinculación se hará en la fábrica de la aplicación.
db = SQLAlchemy()

class Player(db.Model):
    """Representa a un jugador y su progreso."""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    current_step = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    attempts = db.relationship('PlayerAttempt', backref='player', lazy=True)
    stats = db.relationship('PlayerStats', backref='player', uselist=False, lazy=True)
    analysis_reports = db.relationship('AnalysisReport', backref='player', lazy=True)
    
    def set_password(self, password):
        """Establece la contraseña hasheada."""
        import hashlib
        self.password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    def check_password(self, password):
        """Verifica la contraseña."""
        import hashlib
        return self.password_hash == hashlib.sha256(password.encode()).hexdigest()

    def __repr__(self):
        return f'<Player {self.username}>'

class Drill(db.Model):
    """Representa un ejercicio (drill) de poker generado por la IA."""
    id = db.Column(db.Integer, primary_key=True)
    step_number = db.Column(db.Integer, unique=True, nullable=False)
    scenario = db.Column(db.Text, nullable=False)
    guideline = db.Column(db.Text, nullable=True) # Guía de solución generada por IA
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Información estructurada de la mesa de poker
    hero_cards_json = db.Column(db.Text)  # JSON con las cartas del héroe
    board_cards_json = db.Column(db.Text)  # JSON con las cartas del board
    seats_json = db.Column(db.Text)  # JSON con información de otros jugadores
    
    # Información de juego
    pot_size = db.Column(db.Integer, default=0)
    small_blind = db.Column(db.Integer, default=1)
    big_blind = db.Column(db.Integer, default=2)
    hero_stack = db.Column(db.Integer, default=200)
    
    # Opciones de acción disponibles
    can_check = db.Column(db.Boolean, default=False)
    call_amount = db.Column(db.Integer, default=0)
    min_raise = db.Column(db.Integer)

    @property
    def hero_cards(self):
        """Devuelve las cartas del héroe como lista de objetos."""
        if self.hero_cards_json:
            cards_data = json.loads(self.hero_cards_json)
            return [Card(**card) for card in cards_data]
        return []
    
    @hero_cards.setter
    def hero_cards(self, cards):
        """Establece las cartas del héroe desde una lista de objetos Card."""
        if cards:
            self.hero_cards_json = json.dumps([card.__dict__ for card in cards])
        else:
            self.hero_cards_json = None
    
    @property
    def board_cards(self):
        """Devuelve las cartas del board como lista de objetos."""
        if self.board_cards_json:
            cards_data = json.loads(self.board_cards_json)
            return [Card(**card) for card in cards_data]
        return []
    
    @board_cards.setter
    def board_cards(self, cards):
        """Establece las cartas del board desde una lista de objetos Card."""
        if cards:
            self.board_cards_json = json.dumps([card.__dict__ for card in cards])
        else:
            self.board_cards_json = None
    
    @property
    def seats(self):
        """Devuelve la información de los asientos como lista de objetos."""
        if self.seats_json:
            seats_data = json.loads(self.seats_json)
            return [PlayerSeat(**seat) for seat in seats_data]
        return []
    
    @seats.setter
    def seats(self, seats):
        """Establece la información de los asientos desde una lista de objetos PlayerSeat."""
        if seats:
            self.seats_json = json.dumps([seat.__dict__ for seat in seats])
        else:
            self.seats_json = None

    def __repr__(self):
        return f'<Drill for Step {self.step_number}>'


class Card:
    """Representa una carta de poker."""
    def __init__(self, rank, suit):
        self.rank = rank  # 'A', 'K', 'Q', 'J', '10', '9', ..., '2'
        self.suit = suit  # 'hearts', 'diamonds', 'clubs', 'spades'
    
    @property
    def display(self):
        """Devuelve la representación visual de la carta."""
        suit_symbols = {
            'hearts': '♥',
            'diamonds': '♦',
            'clubs': '♣',
            'spades': '♠'
        }
        return f"{self.rank}{suit_symbols.get(self.suit, self.suit[0].upper())}"
    
    @property
    def is_red(self):
        """Devuelve True si la carta es roja (hearts o diamonds)."""
        return self.suit in ['hearts', 'diamonds']


class PlayerSeat:
    """Representa un asiento en la mesa con información del jugador."""
    def __init__(self, position, stack, is_active=False, cards_visible=False):
        self.position = position  # 'UTG', 'MP', 'CO', 'BTN', 'SB', 'BB'
        self.stack = stack  # Stack del jugador
        self.is_active = is_active  # Si es el turno del jugador
        self.cards_visible = cards_visible  # Si se pueden ver las cartas

class PlayerAttempt(db.Model):
    """Guarda el historial de intentos de un jugador para un drill específico."""
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    drill_id = db.Column(db.Integer, db.ForeignKey('drill.id'), nullable=False)
    player_action = db.Column(db.Text, nullable=False)
    ai_feedback = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    drill = db.relationship('Drill')
    
    # Campos para estadísticas y análisis
    action_type = db.Column(db.String(20))  # 'fold', 'call', 'raise', 'check'
    action_size = db.Column(db.Integer)  # Tamaño de la apuesta si aplica
    is_correct = db.Column(db.Boolean)  # Si la acción fue correcta según IA
    difficulty_rating = db.Column(db.Integer)  # 1-5, qué tan difícil era la decisión
    time_taken = db.Column(db.Float)  # Tiempo en segundos para tomar la decisión
    
    # Evaluación objetiva matemática
    effectiveness_percentage = db.Column(db.Float)  # 0-100, efectividad calculada matemáticamente
    hand_strength = db.Column(db.Float)  # 0-100, fuerza de la mano
    
    def __repr__(self):
        return f'<Attempt {self.id} by Player {self.player_id}>'


class PlayerStats(db.Model):
    """Estadísticas compiladas del jugador."""
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False, unique=True)
    
    # Estadísticas generales
    total_drills = db.Column(db.Integer, default=0)
    correct_actions = db.Column(db.Integer, default=0)
    accuracy_rate = db.Column(db.Float, default=0.0)
    avg_time_per_decision = db.Column(db.Float, default=0.0)
    
    # Estadísticas por tipo de acción
    fold_count = db.Column(db.Integer, default=0)
    call_count = db.Column(db.Integer, default=0)
    raise_count = db.Column(db.Integer, default=0)
    check_count = db.Column(db.Integer, default=0)
    
    # Estadísticas por dificultad
    easy_drills_correct = db.Column(db.Integer, default=0)
    medium_drills_correct = db.Column(db.Integer, default=0)
    hard_drills_correct = db.Column(db.Integer, default=0)
    easy_drills_total = db.Column(db.Integer, default=0)
    medium_drills_total = db.Column(db.Integer, default=0)
    hard_drills_total = db.Column(db.Integer, default=0)
    
    # Progreso temporal
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    drills_since_last_analysis = db.Column(db.Integer, default=0)
    
    def __repr__(self):
        return f'<PlayerStats for Player {self.player_id}>'


class AnalysisReport(db.Model):
    """Reportes de análisis periódico generados por IA."""
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    
    # Contenido del análisis
    analysis_text = db.Column(db.Text, nullable=False)
    recommendations = db.Column(db.Text)  # JSON con recomendaciones específicas
    strengths = db.Column(db.Text)  # Fortalezas identificadas
    weaknesses = db.Column(db.Text)  # Áreas de mejora
    
    # Metadatos
    drills_analyzed = db.Column(db.Integer)  # Número de drills analizados
    analysis_date = db.Column(db.DateTime, default=datetime.utcnow)
    accuracy_at_analysis = db.Column(db.Float)  # Accuracy al momento del análisis
    
    def __repr__(self):
        return f'<AnalysisReport {self.id} for Player {self.player_id}>'


class DrillResponse(db.Model):
    """Caché de respuestas de IA para evitar regenerar respuestas idénticas."""
    id = db.Column(db.Integer, primary_key=True)
    
    # Identificadores de la consulta
    scenario_hash = db.Column(db.String(64), nullable=False)  # Hash del escenario
    action_hash = db.Column(db.String(64), nullable=False)  # Hash de la acción del jugador
    combined_hash = db.Column(db.String(64), nullable=False, unique=True)  # Hash combinado único
    
    # Contenido original
    scenario_text = db.Column(db.Text, nullable=False)  # Escenario original
    player_action = db.Column(db.Text, nullable=False)  # Acción original del jugador
    ai_feedback = db.Column(db.Text, nullable=False)  # Respuesta de la IA
    
    # Metadatos
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    usage_count = db.Column(db.Integer, default=1)  # Cuántas veces se ha reutilizado
    last_used = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<DrillResponse {self.id} used {self.usage_count} times>'


# ============================================================================
# SIMULADOR DE POKER - NUEVOS MODELOS
# ============================================================================

class SimulatorGame(db.Model):
    """Representa una sesión de juego en el simulador."""
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    
    # Configuración del juego
    game_name = db.Column(db.String(100), nullable=False)
    game_type = db.Column(db.String(20), default='cash')  # 'cash' o 'tournament'
    stakes = db.Column(db.String(20), default='1/2')  # "1/2", "2/5", etc.
    max_players = db.Column(db.Integer, default=6)
    
    # Configuración de ciegos
    small_blind = db.Column(db.Integer, default=1)
    big_blind = db.Column(db.Integer, default=2)
    ante = db.Column(db.Integer, default=0)
    
    # Estado del juego
    is_active = db.Column(db.Boolean, default=True)
    hero_stack = db.Column(db.Integer, default=200)
    hero_position = db.Column(db.Integer, default=1)  # 1-6 para posición en la mesa
    
    # Metadatos
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_played = db.Column(db.DateTime, default=datetime.utcnow)
    total_hands = db.Column(db.Integer, default=0)
    
    # Relaciones
    hands = db.relationship('SimulatorHand', backref='game', lazy=True)
    opponents = db.relationship('SimulatorOpponent', backref='game', lazy=True)
    
    def __repr__(self):
        return f'<SimulatorGame {self.game_name}>'


class SimulatorOpponent(db.Model):
    """Representa un oponente AI en el simulador."""
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('simulator_game.id'), nullable=False)
    
    # Identificación
    name = db.Column(db.String(50), nullable=False)
    position = db.Column(db.Integer, nullable=False)  # 1-6 posición en la mesa
    avatar = db.Column(db.String(50), default='default')
    
    # Stack y estado
    current_stack = db.Column(db.Integer, default=200)
    is_active = db.Column(db.Boolean, default=True)
    
    # Personalidad de juego (0-100 cada uno)
    tightness = db.Column(db.Integer, default=50)  # Cuán tight es (0=loose, 100=tight)
    aggression = db.Column(db.Integer, default=50)  # Cuán agresivo es
    bluff_frequency = db.Column(db.Integer, default=15)  # % de bluff
    fold_to_pressure = db.Column(db.Integer, default=60)  # % fold bajo presión
    
    # Estadísticas educativas
    vpip = db.Column(db.Float, default=25.0)  # % de manos que juega voluntariamente
    pfr = db.Column(db.Float, default=20.0)   # % de raises preflop
    af = db.Column(db.Float, default=2.5)     # Factor de agresión
    
    # Tendencias específicas
    plays_suited_cards = db.Column(db.Boolean, default=True)
    plays_connectors = db.Column(db.Boolean, default=True)
    respects_position = db.Column(db.Boolean, default=True)
    adjusts_to_opponents = db.Column(db.Boolean, default=False)
    
    def __repr__(self):
        return f'<SimulatorOpponent {self.name} at position {self.position}>'


class SimulatorHand(db.Model):
    """Representa una mano individual jugada en el simulador."""
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('simulator_game.id'), nullable=False)
    player_id = db.Column(db.Integer, db.ForeignKey('player.id'), nullable=False)
    
    # Información básica de la mano
    hand_number = db.Column(db.Integer, nullable=False)
    button_position = db.Column(db.Integer, default=1)
    hero_position = db.Column(db.Integer, nullable=False)

    # Estado actual del juego
    street = db.Column(db.String(10), default='preflop')  # 'preflop', 'flop', 'turn', 'river'
    hero_turn = db.Column(db.Boolean, default=True)  # Si es el turno del héroe
    
    # Cartas
    hero_cards_json = db.Column(db.Text, nullable=False)  # JSON con hole cards del héroe
    board_cards_json = db.Column(db.Text)  # JSON con community cards
    
    # Pot y apuestas
    starting_pot = db.Column(db.Integer, default=3)
    final_pot = db.Column(db.Integer, default=0)
    hero_invested = db.Column(db.Integer, default=0)  # Total invertido por el héroe
    
    # Acciones del héroe por calle (JSON)
    preflop_actions_json = db.Column(db.Text)
    flop_actions_json = db.Column(db.Text)
    turn_actions_json = db.Column(db.Text)
    river_actions_json = db.Column(db.Text)
    
    # Resultado
    hand_result = db.Column(db.String(20))  # 'won', 'lost', 'folded', 'split'
    amount_won = db.Column(db.Integer, default=0)
    showdown_occurred = db.Column(db.Boolean, default=False)
    
    # Análisis y evaluación
    hand_strength_preflop = db.Column(db.Float)
    hand_strength_final = db.Column(db.Float)
    decision_quality_score = db.Column(db.Float)  # 0-100
    
    # Metadatos
    played_at = db.Column(db.DateTime, default=datetime.utcnow)
    duration_seconds = db.Column(db.Integer)  # Tiempo total de la mano
    
    # Información de oponentes activos (JSON)
    opponents_info_json = db.Column(db.Text)  # Estados de oponentes durante la mano
    
    @property
    def hero_cards(self):
        """Devuelve las cartas del héroe como lista de objetos Card."""
        if self.hero_cards_json:
            cards_data = json.loads(self.hero_cards_json)
            return [Card(**card) for card in cards_data]
        return []
    
    @hero_cards.setter
    def hero_cards(self, cards):
        """Establece las cartas del héroe."""
        if cards:
            self.hero_cards_json = json.dumps([card.__dict__ for card in cards])
        else:
            self.hero_cards_json = None
    
    @property
    def board_cards(self):
        """Devuelve las cartas del board como lista de objetos Card."""
        if self.board_cards_json:
            cards_data = json.loads(self.board_cards_json)
            return [Card(**card) for card in cards_data]
        return []
    
    @board_cards.setter
    def board_cards(self, cards):
        """Establece las cartas del board."""
        if cards:
            self.board_cards_json = json.dumps([card.__dict__ for card in cards])
        else:
            self.board_cards_json = None
    
    def __repr__(self):
        return f'<SimulatorHand {self.hand_number} in Game {self.game_id}>'
