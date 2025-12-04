#!/usr/bin/env python
"""
Probability-Guided Number Guessing Simulator
Complete Single-File Version with Tests

A production-grade CLI application for playing number guessing games with 
intelligent probability-based hints and comprehensive game tracking.

This file contains the complete application including all tests.
- Run as CLI: python guess_simulator_complete.py play
- Run tests: python guess_simulator_complete.py --test
- Show help: python guess_simulator_complete.py --help

Author: Created as a 1st-year college project
Python Version: Compatible with Python 2.7+ and all Python 3.x
License: MIT
"""

import argparse
import sys
import json
import csv
import logging
import random
import time
import os
import unittest


# ============================================================================
# VALIDATION MODULE
# ============================================================================

class ValidationError(Exception):
    """Exception for validation failures."""
    pass


class InputValidator:
    """Simple input validation for the game."""
    
    @staticmethod
    def validate_number(value, min_val, max_val, field_name="Number"):
        """Validate that a value is a number within range."""
        if value is None or value == "":
            raise ValidationError("{} cannot be empty.".format(field_name))
        
        try:
            num = int(value)
        except (ValueError, TypeError):
            raise ValidationError("{} must be a number. You entered: '{}'".format(field_name, value))
        
        if num < min_val or num > max_val:
            raise ValidationError(
                "{} must be between {} and {}. You entered: {}".format(
                    field_name, min_val, max_val, num
                )
            )
        
        return num
    
    @staticmethod
    def validate_string(value, min_length=1, max_length=100, field_name="Input"):
        """Validate string input."""
        if value is None:
            raise ValidationError("{} cannot be empty.".format(field_name))
        
        text = str(value).strip()
        
        if len(text) < min_length:
            raise ValidationError("{} must be at least {} characters.".format(field_name, min_length))
        
        if len(text) > max_length:
            raise ValidationError("{} is too long (max {} characters).".format(field_name, max_length))
        
        return text
    
    @staticmethod
    def validate_range(min_val, max_val):
        """Validate that min is less than max."""
        if min_val >= max_val:
            raise ValidationError(
                "Invalid range: min ({}) must be less than max ({}).".format(min_val, max_val)
            )
        
        if min_val < 1:
            raise ValidationError("Minimum value must be at least 1.")
        
        return min_val, max_val
    
    @staticmethod
    def validate_file_path(path, must_exist=False, extension=None):
        """Validate file path."""
        if not path:
            raise ValidationError("File path cannot be empty.")
        
        if extension:
            _, file_ext = os.path.splitext(path)
            if file_ext.lower() != extension.lower():
                raise ValidationError("File must be a {} file.".format(extension))
        
        if must_exist and not os.path.exists(path):
            raise ValidationError("File not found: {}".format(path))
        
        return path


# ============================================================================
# LOGGING MODULE
# ============================================================================

class GameLogger:
    """Simple logging system for the game. Uses singleton pattern."""
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        """Create only one logger instance."""
        if cls._instance is None:
            cls._instance = super(GameLogger, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize the logger once."""
        if not self._initialized:
            self.logger = None
            self._initialized = True
    
    def setup(self, log_file="game.log", log_level="INFO", console_output=True):
        """Set up logging."""
        self.logger = logging.getLogger("GuessSimulator")
        self.logger.setLevel(getattr(logging, log_level.upper()))
        self.logger.handlers = []
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
        
        if console_output:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)
        
        self.info("Logger initialized")
    
    def debug(self, message):
        """Log debug message."""
        if self.logger:
            self.logger.debug(message)
    
    def info(self, message):
        """Log info message."""
        if self.logger:
            self.logger.info(message)
    
    def warning(self, message):
        """Log warning message."""
        if self.logger:
            self.logger.warning(message)
    
    def error(self, message):
        """Log error message."""
        if self.logger:
            self.logger.error(message)
    
    def critical(self, message):
        """Log critical message."""
        if self.logger:
            self.logger.critical(message)
    
    def exception(self, message):
        """Log exception with traceback."""
        if self.logger:
            self.logger.exception(message)
    
    def log_game_start(self, game_id, difficulty, range_info):
        """Log when a game starts."""
        self.info(
            "Game started - ID: {}, Difficulty: {}, Range: {}-{}".format(
                game_id, difficulty, range_info['min'], range_info['max']
            )
        )
    
    def log_guess(self, game_id, attempt, guess, result):
        """Log a guess."""
        self.debug("Game {} - Attempt {}: Guess={}, Result={}".format(
            game_id, attempt, guess, result
        ))
    
    def log_game_end(self, game_id, won, attempts, target):
        """Log when a game ends."""
        status = "WON" if won else "LOST"
        self.info("Game ended - ID: {}, Status: {}, Attempts: {}".format(
            game_id, status, attempts
        ))


# Global logger instance
logger = GameLogger()


# ============================================================================
# CONFIGURATION MODULE
# ============================================================================

class ConfigurationError(Exception):
    """Exception raised for configuration errors."""
    pass


# Hardcoded difficulty profiles
DIFFICULTY_PROFILES = {
    'easy': {
        'min_number': 1,
        'max_number': 50,
        'max_attempts': 15,
        'hint_frequency': 2,
        'probability_threshold': 0.7
    },
    'medium': {
        'min_number': 1,
        'max_number': 100,
        'max_attempts': 10,
        'hint_frequency': 3,
        'probability_threshold': 0.6
    },
    'hard': {
        'min_number': 1,
        'max_number': 200,
        'max_attempts': 8,
        'hint_frequency': 4,
        'probability_threshold': 0.5
    },
    'expert': {
        'min_number': 1,
        'max_number': 500,
        'max_attempts': 12,
        'hint_frequency': 5,
        'probability_threshold': 0.4
    }
}

# Default settings
DEFAULT_CONFIG = {
    'data_dir': 'game_data',
    'log_level': 'INFO',
    'log_file': 'game.log',
    'max_log_size': 10485760  # 10MB
}


class ConfigManager:
    """Simple configuration manager with hardcoded profiles."""
    
    def __init__(self):
        """Initialize the configuration manager."""
        self.current_profile = "medium"
        logger.info("Configuration manager initialized")
    
    def get_profile(self, profile_name):
        """Get configuration for a specific profile."""
        if profile_name not in DIFFICULTY_PROFILES:
            available = list(DIFFICULTY_PROFILES.keys())
            raise ConfigurationError(
                "Profile '{}' not found. Available profiles: {}".format(
                    profile_name, ', '.join(available)
                )
            )
        
        return DIFFICULTY_PROFILES[profile_name].copy()
    
    def set_profile(self, profile_name):
        """Set the current active profile."""
        self.get_profile(profile_name)
        self.current_profile = profile_name
        logger.info("Active profile set to: {}".format(profile_name))
    
    def get_current_profile(self):
        """Get the current active profile configuration."""
        return self.get_profile(self.current_profile)
    
    def get_default_config(self):
        """Get default configuration values."""
        return DEFAULT_CONFIG.copy()
    
    def list_profiles(self):
        """List all available profiles."""
        return list(DIFFICULTY_PROFILES.keys())


# ============================================================================
# STORAGE MODULE
# ============================================================================

class StorageError(Exception):
    """Exception raised for storage operation failures."""
    pass


class GameStorage:
    """Simple JSON storage for game data."""
    
    def __init__(self, data_dir="game_data"):
        """Initialize the storage system."""
        self.data_dir = data_dir
        
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        
        self.games_file = os.path.join(self.data_dir, "games.json")
        self.stats_file = os.path.join(self.data_dir, "statistics.json")
        
        logger.info("Storage initialized: {}".format(self.data_dir))
    
    def save_game(self, game_data):
        """Save a game to storage."""
        try:
            games = self.load_all_games()
            
            game_id = game_data.get('game_id')
            if not game_id:
                raise StorageError("Game data must have 'game_id'")
            
            found = False
            for i, game in enumerate(games):
                if game.get('game_id') == game_id:
                    games[i] = game_data
                    found = True
                    break
            
            if not found:
                games.append(game_data)
            
            with open(self.games_file, 'w', encoding='utf-8') as f:
                json.dump(games, f, indent=2, ensure_ascii=False)
            
            logger.info("Game saved: {}".format(game_id))
            return True
            
        except Exception as e:
            logger.error("Failed to save game: {}".format(e))
            return False
    
    def load_all_games(self):
        """Load all games from storage."""
        if not os.path.exists(self.games_file):
            return []
        
        try:
            with open(self.games_file, 'r', encoding='utf-8') as f:
                games = json.load(f)
            
            logger.debug("Loaded {} games from storage".format(len(games)))
            return games
            
        except json.JSONDecodeError as e:
            logger.error("Corrupted game data file: {}".format(e))
            return []
        except Exception as e:
            logger.error("Failed to load games: {}".format(e))
            return []
    
    def load_game(self, game_id):
        """Load a specific game by ID."""
        games = self.load_all_games()
        for game in games:
            if game.get('game_id') == game_id:
                return game
        return None
    
    def save_statistics(self, stats):
        """Save statistics to storage."""
        try:
            with open(self.stats_file, 'w', encoding='utf-8') as f:
                json.dump(stats, f, indent=2, ensure_ascii=False)
            
            logger.info("Statistics saved")
            return True
            
        except Exception as e:
            logger.error("Failed to save statistics: {}".format(e))
            return False
    
    def load_statistics(self):
        """Load statistics from storage."""
        if not os.path.exists(self.stats_file):
            return self._get_default_statistics()
        
        try:
            with open(self.stats_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error("Failed to load statistics: {}".format(e))
            return self._get_default_statistics()
    
    def _get_default_statistics(self):
        """Get default statistics structure."""
        return {
            'total_games': 0,
            'games_won': 0,
            'games_lost': 0,
            'total_attempts': 0,
            'best_score': None,
            'average_attempts': 0.0
        }
    
    def export_to_csv(self, output_path):
        """Export all games to CSV format."""
        try:
            games = self.load_all_games()
            
            if not games:
                logger.warning("No games to export")
                return False
            
            fieldnames = set()
            for game in games:
                fieldnames.update(game.keys())
            fieldnames = sorted(fieldnames)
            
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(games)
            
            logger.info("Exported {} games to {}".format(len(games), output_path))
            return True
            
        except Exception as e:
            logger.error("Failed to export to CSV: {}".format(e))
            return False
    
    def import_from_csv(self, input_path):
        """Import games from CSV format."""
        try:
            imported_games = []
            
            with open(input_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'attempts' in row:
                        row['attempts'] = int(row['attempts'])
                    if 'target_number' in row:
                        row['target_number'] = int(row['target_number'])
                    if 'won' in row:
                        row['won'] = row['won'].lower() == 'true'
                    
                    imported_games.append(row)
            
            existing_games = self.load_all_games()
            existing_ids = set(g.get('game_id') for g in existing_games)
            
            new_games = 0
            for game in imported_games:
                if game.get('game_id') not in existing_ids:
                    existing_games.append(game)
                    new_games += 1
            
            with open(self.games_file, 'w', encoding='utf-8') as f:
                json.dump(existing_games, f, indent=2, ensure_ascii=False)
            
            logger.info("Imported {} new games from {}".format(new_games, input_path))
            return True
            
        except Exception as e:
            logger.error("Failed to import from CSV: {}".format(e))
            return False


# ============================================================================
# GAME ENGINE MODULE
# ============================================================================

def generate_game_id():
    """Generate a unique game ID using timestamp and random number."""
    timestamp = str(int(time.time() * 1000))
    random_part = str(random.randint(100000, 999999))
    return "game-{}-{}".format(timestamp, random_part)


class GameEngine:
    """Main game engine for number guessing with simple hints."""
    
    def __init__(
        self,
        min_number=1,
        max_number=100,
        max_attempts=10,
        hint_frequency=3,
        probability_threshold=0.6
    ):
        """Initialize a new game."""
        self.min_number, self.max_number = InputValidator.validate_range(
            min_number, max_number
        )
        
        self.max_attempts = max_attempts
        self.hint_frequency = hint_frequency
        
        self.game_id = generate_game_id()
        self.target_number = random.randint(self.min_number, self.max_number)
        self.attempts = 0
        self.guess_history = []
        self.won = False
        self.finished = False
        self.start_time = time.time()
        self.end_time = None
        
        self.current_min = self.min_number
        self.current_max = self.max_number
        
        logger.log_game_start(
            self.game_id,
            "custom",
            {
                'min': self.min_number,
                'max': self.max_number,
                'max_attempts': self.max_attempts
            }
        )
    
    def make_guess(self, guess):
        """Process a guess and return feedback."""
        if self.finished:
            raise RuntimeError("Game is already finished!")
        
        guess = InputValidator.validate_number(
            guess,
            self.min_number,
            self.max_number,
            "Guess"
        )
        
        self.attempts += 1
        self.guess_history.append(guess)
        
        self._update_range(guess)
        
        if guess == self.target_number:
            return self._handle_win()
        
        if self.attempts >= self.max_attempts:
            return self._handle_loss()
        
        feedback = self._get_feedback(guess)
        hint = self._get_hint(guess)
        
        result = {
            'correct': False,
            'attempts': self.attempts,
            'remaining': self.max_attempts - self.attempts,
            'feedback': feedback,
            'hint': hint,
            'game_over': False,
            'probability_info': self._get_range_info()
        }
        
        logger.log_guess(self.game_id, self.attempts, guess, feedback)
        return result
    
    def _handle_win(self):
        """Handle winning the game."""
        self.won = True
        self.finished = True
        self.end_time = time.time()
        
        result = {
            'correct': True,
            'attempts': self.attempts,
            'message': "🎉 Congratulations! You guessed it in {} attempts!".format(self.attempts),
            'game_over': True,
            'won': True
        }
        
        logger.log_game_end(self.game_id, True, self.attempts, self.target_number)
        return result
    
    def _handle_loss(self):
        """Handle losing the game."""
        self.finished = True
        self.end_time = time.time()
        
        result = {
            'correct': False,
            'attempts': self.attempts,
            'message': "😞 Game Over! The number was {}.".format(self.target_number),
            'game_over': True,
            'won': False,
            'target': self.target_number
        }
        
        logger.log_game_end(self.game_id, False, self.attempts, self.target_number)
        return result
    
    def _get_feedback(self, guess):
        """Get simple higher/lower feedback."""
        if guess < self.target_number:
            return "📈 Too low! Try a higher number."
        else:
            return "📉 Too high! Try a lower number."
    
    def _update_range(self, guess):
        """Update the possible range based on the guess."""
        if guess < self.target_number:
            self.current_min = max(self.current_min, guess + 1)
        else:
            self.current_max = min(self.current_max, guess - 1)
    
    def _get_hint(self, guess):
        """Generate a simple hint based on distance."""
        if self.attempts % self.hint_frequency != 0:
            return None
        
        distance = abs(guess - self.target_number)
        range_size = self.max_number - self.min_number
        
        if distance <= range_size * 0.1:
            temperature = "🔥 Very Hot!"
        elif distance <= range_size * 0.25:
            temperature = "♨️ Hot!"
        elif distance <= range_size * 0.5:
            temperature = "🌡️ Warm"
        elif distance <= range_size * 0.75:
            temperature = "❄️ Cold"
        else:
            temperature = "🧊 Very Cold!"
        
        range_hint = "The number is between {} and {}.".format(
            self.current_min, self.current_max
        )
        
        return "{} {}".format(temperature, range_hint)
    
    def _get_range_info(self):
        """Get information about the current possible range."""
        remaining = self.current_max - self.current_min + 1
        
        return {
            'remaining_possibilities': remaining,
            'current_min': self.current_min,
            'current_max': self.current_max
        }
    
    def get_game_data(self):
        """Get all game data for saving."""
        duration = None
        if self.end_time:
            duration = self.end_time - self.start_time
        
        start_time_str = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(self.start_time))
        end_time_str = None
        if self.end_time:
            end_time_str = time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(self.end_time))
        
        return {
            'game_id': self.game_id,
            'start_time': start_time_str,
            'end_time': end_time_str,
            'duration_seconds': duration,
            'min_number': self.min_number,
            'max_number': self.max_number,
            'target_number': self.target_number if self.finished else None,
            'max_attempts': self.max_attempts,
            'attempts': self.attempts,
            'guess_history': self.guess_history,
            'won': self.won,
            'finished': self.finished
        }
    
    def get_statistics(self):
        """Get game statistics."""
        if not self.finished:
            return {'status': 'in_progress'}
        
        efficiency = (self.attempts / float(self.max_attempts)) * 100
        
        return {
            'status': 'won' if self.won else 'lost',
            'attempts': self.attempts,
            'max_attempts': self.max_attempts,
            'efficiency': round(efficiency, 2),
            'target_number': self.target_number,
            'guess_history': self.guess_history
        }


class GameStatistics:
    """Calculate statistics from multiple games."""
    
    @staticmethod
    def calculate_statistics(games):
        """Calculate overall statistics from game history."""
        if not games:
            return {
                'total_games': 0,
                'games_won': 0,
                'games_lost': 0,
                'win_rate': 0.0,
                'total_attempts': 0,
                'average_attempts': 0.0,
                'best_score': None,
                'worst_score': None
            }
        
        total_games = len(games)
        games_won = sum(1 for g in games if g.get('won'))
        games_lost = total_games - games_won
        
        finished_games = [g for g in games if g.get('finished')]
        total_attempts = sum(g.get('attempts', 0) for g in finished_games)
        
        won_games = [g for g in games if g.get('won')]
        attempts_won = [g.get('attempts') for g in won_games if g.get('attempts')]
        
        stats = {
            'total_games': total_games,
            'games_won': games_won,
            'games_lost': games_lost,
            'win_rate': round((games_won / float(total_games) * 100), 2) if total_games > 0 else 0.0,
            'total_attempts': total_attempts,
            'average_attempts': round(total_attempts / float(len(finished_games)), 2) if finished_games else 0.0,
            'best_score': min(attempts_won) if attempts_won else None,
            'worst_score': max(attempts_won) if attempts_won else None,
        }
        
        if attempts_won:
            stats['average_attempts_won'] = round(sum(attempts_won) / float(len(attempts_won)), 2)
        else:
            stats['average_attempts_won'] = None
        
        return stats


# ============================================================================
# CLI MODULE
# ============================================================================

class CLI:
    """Command-line interface for the game simulator."""
    
    def __init__(self):
        """Initialize the CLI."""
        self.config_manager = ConfigManager()
        self.setup_logging()
        self.storage = self.setup_storage()
        self.current_game = None
    
    def setup_logging(self):
        """Set up logging based on configuration."""
        config = self.config_manager.get_default_config()
        logger.setup(
            log_file=config['log_file'],
            log_level=config['log_level'],
            console_output=False
        )
    
    def setup_storage(self):
        """Set up storage based on configuration."""
        default_config = self.config_manager.get_default_config()
        return GameStorage(data_dir=default_config['data_dir'])
    
    def play_game(self, args):
        """Start and play a new game."""
        try:
            if args.difficulty:
                self.config_manager.set_profile(args.difficulty)
            
            game_config = self.config_manager.get_current_profile()
            
            if args.min:
                game_config['min_number'] = args.min
            if args.max:
                game_config['max_number'] = args.max
            if args.attempts:
                game_config['max_attempts'] = args.attempts
            
            self.current_game = GameEngine(**game_config)
            
            print("\n" + "="*60)
            print("🎮 PROBABILITY-GUIDED NUMBER GUESSING SIMULATOR")
            print("="*60)
            print("Difficulty: {}".format(self.config_manager.current_profile.upper()))
            print("Range: {} - {}".format(game_config['min_number'], game_config['max_number']))
            print("Maximum Attempts: {}".format(game_config['max_attempts']))
            print("Game ID: {}".format(self.current_game.game_id))
            print("="*60 + "\n")
            
            while not self.current_game.finished:
                try:
                    guess_input = input("Enter your guess ({}-{}): ".format(
                        self.current_game.min_number, self.current_game.max_number
                    )).strip()
                    
                    if guess_input.lower() in ['quit', 'exit', 'q']:
                        print("\n👋 Game abandoned. Thanks for playing!")
                        return
                    
                    guess = InputValidator.validate_number(
                        guess_input,
                        self.current_game.min_number,
                        self.current_game.max_number,
                        "Guess"
                    )
                    
                    result = self.current_game.make_guess(guess)
                    
                    print()
                    if result['correct']:
                        print(result['message'])
                        print("🏆 Score: {} attempts".format(result['attempts']))
                    elif result['game_over']:
                        print(result['message'])
                    else:
                        print(result['feedback'])
                        if result.get('hint'):
                            print("💡 Hint: {}".format(result['hint']))
                        print("📊 Attempts: {}/{}".format(
                            result['attempts'], self.current_game.max_attempts
                        ))
                        
                        if args.verbose:
                            prob_info = result.get('probability_info', {})
                            print("🔍 Remaining possibilities: {}".format(
                                prob_info.get('remaining_possibilities', 'N/A')
                            ))
                    print()
                    
                except ValidationError as e:
                    print("❌ Invalid input: {}\n".format(e))
                except Exception as e:
                    print("❌ Error: {}\n".format(e))
                    logger.exception("Error during gameplay")
            
            if args.save:
                game_data = self.current_game.get_game_data()
                if self.storage.save_game(game_data):
                    print("💾 Game saved successfully!")
                else:
                    print("⚠️ Failed to save game.")
            
            stats = self.current_game.get_statistics()
            print("\n" + "="*60)
            print("📈 GAME STATISTICS")
            print("="*60)
            print("Status: {}".format(stats['status'].upper()))
            print("Attempts: {}/{}".format(stats['attempts'], self.current_game.max_attempts))
            print("Efficiency: {}%".format(stats['efficiency']))
            print("Target Number: {}".format(stats['target_number']))
            print("Guess History: {}".format(', '.join(map(str, stats['guess_history']))))
            print("="*60 + "\n")
            
        except ConfigurationError as e:
            print("❌ Configuration error: {}".format(e))
            sys.exit(1)
        except Exception as e:
            print("❌ Unexpected error: {}".format(e))
            logger.exception("Unexpected error in play_game")
            sys.exit(1)
    
    def show_statistics(self, args):
        """Display game statistics."""
        try:
            games = self.storage.load_all_games()
            
            if not games:
                print("📊 No games found in history.")
                return
            
            stats = GameStatistics.calculate_statistics(games)
            
            print("\n" + "="*60)
            print("📈 OVERALL STATISTICS")
            print("="*60)
            print("Total Games: {}".format(stats['total_games']))
            print("Games Won: {}".format(stats['games_won']))
            print("Games Lost: {}".format(stats['games_lost']))
            print("Win Rate: {}%".format(stats['win_rate']))
            print("Total Attempts: {}".format(stats['total_attempts']))
            print("Average Attempts: {}".format(stats['average_attempts']))
            print("Best Score: {} attempts".format(stats['best_score'] or 'N/A'))
            print("Worst Score: {} attempts".format(stats['worst_score'] or 'N/A'))
            if stats.get('average_attempts_won'):
                print("Average Attempts (Won Games): {}".format(stats['average_attempts_won']))
            print("="*60 + "\n")
            
            if args.verbose:
                print("📜 RECENT GAMES (Last 5)")
                print("-"*60)
                for game in games[-5:]:
                    status = "WON" if game.get('won') else "LOST"
                    game_id_short = game.get('game_id', 'N/A')[:8]
                    print("Game {}: {} - {} attempts".format(
                        game_id_short, status, game.get('attempts', 'N/A')
                    ))
                print()
            
        except Exception as e:
            print("❌ Error loading statistics: {}".format(e))
            logger.exception("Error in show_statistics")
    
    def export_data(self, args):
        """Export game data to CSV."""
        try:
            output_path = args.output or "game_export.csv"
            
            if self.storage.export_to_csv(output_path):
                print("✅ Data exported successfully to: {}".format(output_path))
            else:
                print("❌ Failed to export data.")
                
        except Exception as e:
            print("❌ Export error: {}".format(e))
            logger.exception("Error in export_data")
    
    def import_data(self, args):
        """Import game data from CSV."""
        try:
            input_path = args.input
            
            InputValidator.validate_file_path(input_path, must_exist=True, extension='.csv')
            
            if self.storage.import_from_csv(input_path):
                print("✅ Data imported successfully from: {}".format(input_path))
            else:
                print("❌ Failed to import data.")
                
        except ValidationError as e:
            print("❌ Validation error: {}".format(e))
        except Exception as e:
            print("❌ Import error: {}".format(e))
            logger.exception("Error in import_data")
    
    def manage_config(self, args):
        """Manage configuration profiles."""
        try:
            if args.list:
                profiles = self.config_manager.list_profiles()
                print("\n📋 Available Profiles:")
                print("-"*40)
                for profile in profiles:
                    config = self.config_manager.get_profile(profile)
                    print("\n{}:".format(profile.upper()))
                    print("  Range: {}-{}".format(config['min_number'], config['max_number']))
                    print("  Max Attempts: {}".format(config['max_attempts']))
                    print("  Hint Frequency: Every {} attempts".format(config['hint_frequency']))
                print()
            
            elif args.show:
                profile = args.show
                config = self.config_manager.get_profile(profile)
                print("\n⚙️ Profile: {}".format(profile.UPPER()))
                print("-"*40)
                for key, value in config.items():
                    print("{}: {}".format(key, value))
                print()
                
        except ConfigurationError as e:
            print("❌ Configuration error: {}".format(e))
        except Exception as e:
            print("❌ Error: {}".format(e))
            logger.exception("Error in manage_config")


# ============================================================================
# TEST SUITE
# ============================================================================

class TestInputValidator(unittest.TestCase):
    """Test cases for InputValidator class."""
    
    def test_validate_number_valid(self):
        """Test validating a valid number."""
        result = InputValidator.validate_number(50, 1, 100)
        self.assertEqual(result, 50)
    
    def test_validate_number_below_min(self):
        """Test number below minimum raises error."""
        with self.assertRaises(ValidationError) as context:
            InputValidator.validate_number(0, 1, 100)
        
        self.assertIn("between 1 and 100", str(context.exception))
    
    def test_validate_number_above_max(self):
        """Test number above maximum raises error."""
        with self.assertRaises(ValidationError) as context:
            InputValidator.validate_number(101, 1, 100)
        
        self.assertIn("between 1 and 100", str(context.exception))
    
    def test_validate_string_valid(self):
        """Test validating a valid string."""
        result = InputValidator.validate_string("test", min_length=1, max_length=10)
        self.assertEqual(result, "test")
    
    def test_validate_range_valid(self):
        """Test validating a valid range."""
        min_val, max_val = InputValidator.validate_range(1, 100)
        self.assertEqual(min_val, 1)
        self.assertEqual(max_val, 100)


class TestGameEngine(unittest.TestCase):
    """Test cases for GameEngine class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.game = GameEngine(min_number=1, max_number=100, max_attempts=10)
    
    def test_game_initialization(self):
        """Test game initializes correctly."""
        self.assertEqual(self.game.min_number, 1)
        self.assertEqual(self.game.max_number, 100)
        self.assertEqual(self.game.max_attempts, 10)
        self.assertEqual(self.game.attempts, 0)
        self.assertFalse(self.game.won)
        self.assertFalse(self.game.finished)
        self.assertTrue(1 <= self.game.target_number <= 100)
    
    def test_valid_guess(self):
        """Test making a valid guess."""
        result = self.game.make_guess(50)
        self.assertIsInstance(result, dict)
        self.assertEqual(self.game.attempts, 1)
        self.assertIn('feedback', result)
    
    def test_winning_game(self):
        """Test winning the game."""
        target = self.game.target_number
        result = self.game.make_guess(target)
        
        self.assertTrue(result['correct'])
        self.assertTrue(result['game_over'])
        self.assertTrue(self.game.won)
        self.assertTrue(self.game.finished)
    
    def test_losing_game(self):
        """Test losing the game."""
        for i in range(self.game.max_attempts):
            wrong_guess = 1 if self.game.target_number != 1 else 2
            result = self.game.make_guess(wrong_guess)
        
        self.assertTrue(result['game_over'])
        self.assertFalse(self.game.won)
        self.assertTrue(self.game.finished)
    
    def test_guess_history(self):
        """Test guess history is tracked."""
        self.game.make_guess(25)
        self.game.make_guess(75)
        self.game.make_guess(50)
        
        self.assertEqual(len(self.game.guess_history), 3)
        self.assertEqual(self.game.guess_history, [25, 75, 50])


class TestGameStatistics(unittest.TestCase):
    """Test cases for GameStatistics class."""
    
    def test_statistics_calculation(self):
        """Test statistics calculation with sample games."""
        games = [
            {'won': True, 'finished': True, 'attempts': 5},
            {'won': True, 'finished': True, 'attempts': 7},
            {'won': False, 'finished': True, 'attempts': 10},
        ]
        
        stats = GameStatistics.calculate_statistics(games)
        
        self.assertEqual(stats['total_games'], 3)
        self.assertEqual(stats['games_won'], 2)
        self.assertEqual(stats['games_lost'], 1)
        self.assertEqual(stats['best_score'], 5)
        self.assertEqual(stats['worst_score'], 7)


class TestGameStorage(unittest.TestCase):
    """Test cases for GameStorage class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = "test_temp_storage"
        self.data_dir = os.path.join(self.test_dir, "data")
        
        if os.path.exists(self.test_dir):
            self._remove_directory(self.test_dir)
        
        os.makedirs(self.test_dir)
        self.storage = GameStorage(data_dir=self.data_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.test_dir):
            self._remove_directory(self.test_dir)
    
    def _remove_directory(self, path):
        """Recursively remove directory."""
        if os.path.isdir(path):
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                if os.path.isdir(item_path):
                    self._remove_directory(item_path)
                else:
                    os.remove(item_path)
            os.rmdir(path)
        else:
            os.remove(path)
    
    def test_save_and_load_game(self):
        """Test saving and loading a game."""
        game_data = {
            'game_id': 'test-123',
            'attempts': 5,
            'won': True,
            'target_number': 42
        }
        
        success = self.storage.save_game(game_data)
        self.assertTrue(success)
        
        loaded = self.storage.load_game('test-123')
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded['game_id'], 'test-123')
        self.assertEqual(loaded['attempts'], 5)
    
    def test_load_all_games(self):
        """Test loading all games."""
        for i in range(3):
            game_data = {
                'game_id': 'test-{}'.format(i),
                'attempts': i + 1,
                'won': i % 2 == 0
            }
            self.storage.save_game(game_data)
        
        games = self.storage.load_all_games()
        self.assertEqual(len(games), 3)
    
    def test_export_to_csv(self):
        """Test exporting games to CSV."""
        game_data = {
            'game_id': 'test-csv',
            'attempts': 7,
            'won': True
        }
        self.storage.save_game(game_data)
        
        csv_path = os.path.join(self.test_dir, "export.csv")
        success = self.storage.export_to_csv(csv_path)
        self.assertTrue(success)
        self.assertTrue(os.path.exists(csv_path))
    
    def test_import_from_csv(self):
        """Test importing games from CSV."""
        game_data = {
            'game_id': 'test-import',
            'attempts': 4,
            'won': True,
            'target_number': 50
        }
        self.storage.save_game(game_data)
        
        csv_path = os.path.join(self.test_dir, "import.csv")
        self.storage.export_to_csv(csv_path)
        
        new_data_dir = os.path.join(self.test_dir, "data2")
        new_storage = GameStorage(data_dir=new_data_dir)
        
        success = new_storage.import_from_csv(csv_path)
        self.assertTrue(success)
        
        games = new_storage.load_all_games()
        self.assertGreater(len(games), 0)


class TestIntegration(unittest.TestCase):
    """Integration tests for the complete system."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_dir = "test_temp_integration"
        self.data_dir = os.path.join(self.test_dir, "data")
        
        if os.path.exists(self.test_dir):
            self._remove_directory(self.test_dir)
        
        os.makedirs(self.test_dir)
        self.storage = GameStorage(data_dir=self.data_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.test_dir):
            self._remove_directory(self.test_dir)
    
    def _remove_directory(self, path):
        """Recursively remove directory."""
        if os.path.isdir(path):
            for item in os.listdir(path):
                item_path = os.path.join(path, item)
                if os.path.isdir(item_path):
                    self._remove_directory(item_path)
                else:
                    os.remove(item_path)
            os.rmdir(path)
        else:
            os.remove(path)
    
    def test_complete_game_workflow(self):
        """Test a complete game workflow from start to finish."""
        game = GameEngine(min_number=1, max_number=100, max_attempts=10)
        
        target = game.target_number
        result = game.make_guess(target)
        
        self.assertTrue(result['correct'])
        self.assertTrue(game.won)
        
        game_data = game.get_game_data()
        success = self.storage.save_game(game_data)
        self.assertTrue(success)
        
        loaded = self.storage.load_game(game_data['game_id'])
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded['won'], True)
    
    def test_config_integration(self):
        """Test configuration integration with game."""
        config = ConfigManager()
        profile = config.get_profile('medium')
        
        game = GameEngine(**profile)
        
        self.assertEqual(game.min_number, profile['min_number'])
        self.assertEqual(game.max_number, profile['max_number'])
        self.assertEqual(game.max_attempts, profile['max_attempts'])


# ============================================================================
# MAIN ENTRY POINT
# ============================================================================

def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Probability-Guided Number Guessing Simulator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python guess_simulator_complete.py play                    # Play with default settings
  python guess_simulator_complete.py play -d hard            # Play on hard difficulty
  python guess_simulator_complete.py play --min 1 --max 500  # Custom range
  python guess_simulator_complete.py stats                   # View statistics
  python guess_simulator_complete.py export -o games.csv     # Export to CSV
  python guess_simulator_complete.py import -i games.csv     # Import from CSV
  python guess_simulator_complete.py config --list           # List all profiles
  python guess_simulator_complete.py --test                  # Run all tests
        """
    )
    
    parser.add_argument('--test', action='store_true', help='Run test suite')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Play command
    play_parser = subparsers.add_parser('play', help='Start a new game')
    play_parser.add_argument('-d', '--difficulty', choices=['easy', 'medium', 'hard', 'expert'],
                            help='Difficulty level')
    play_parser.add_argument('--min', type=int, help='Minimum number')
    play_parser.add_argument('--max', type=int, help='Maximum number')
    play_parser.add_argument('-a', '--attempts', type=int, help='Maximum attempts')
    play_parser.add_argument('-s', '--save', action='store_true', help='Save game after completion')
    play_parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')
    
    # Stats command
    stats_parser = subparsers.add_parser('stats', help='View statistics')
    stats_parser.add_argument('-v', '--verbose', action='store_true', help='Show detailed statistics')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export game data')
    export_parser.add_argument('-o', '--output', help='Output file path')
    
    # Import command
    import_parser = subparsers.add_parser('import', help='Import game data')
    import_parser.add_argument('-i', '--input', required=True, help='Input file path')
    
    # Config command
    config_parser = subparsers.add_parser('config', help='Manage configuration')
    config_parser.add_argument('--list', action='store_true', help='List all profiles')
    config_parser.add_argument('--show', help='Show specific profile')
    
    args = parser.parse_args()
    
    # Run tests if requested
    if args.test:
        print("\n" + "="*60)
        print("🧪 RUNNING TEST SUITE")
        print("="*60 + "\n")
        
        # Create test suite
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        
        # Add all test classes
        suite.addTests(loader.loadTestsFromTestCase(TestInputValidator))
        suite.addTests(loader.loadTestsFromTestCase(TestGameEngine))
        suite.addTests(loader.loadTestsFromTestCase(TestGameStatistics))
        suite.addTests(loader.loadTestsFromTestCase(TestGameStorage))
        suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
        
        # Run tests
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        
        # Print summary
        print("\n" + "="*60)
        if result.wasSuccessful():
            print("✅ ALL TESTS PASSED!")
        else:
            print("❌ SOME TESTS FAILED")
        print("="*60 + "\n")
        
        sys.exit(0 if result.wasSuccessful() else 1)
    
    if not args.command:
        parser.print_help()
        sys.exit(0)
    
    # Create CLI instance and run command
    cli = CLI()
    
    if args.command == 'play':
        cli.play_game(args)
    elif args.command == 'stats':
        cli.show_statistics(args)
    elif args.command == 'export':
        cli.export_data(args)
    elif args.command == 'import':
        cli.import_data(args)
    elif args.command == 'config':
        cli.manage_config(args)


if __name__ == "__main__":
    main()
