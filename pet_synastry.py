"""
Pet-Owner Synastry Calculator
Calculates astrological compatibility between pets (cats, dogs) and their owners
incorporating breed characteristics, birth timing, and planetary aspects.

Supports:
- Cats (35 breeds)
- Dogs (35+ breeds)

Follows Carl Jung's principle that all living beings carry archetypal
energies influenced by celestial positions at the moment of birth.
"""

import swisseph as swe
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

from i18n import current_lang
from locales import localized
import pet_i18n as pi
import pet_model as pm
import scoring
from pet_i18n import tx

# Initialize Swiss Ephemeris
swe.set_ephe_path(None)

# Zodiac signs
SIGNS = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo',
         'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']

# Elements and their compatibility
ELEMENTS = {
    'Fire': ['Aries', 'Leo', 'Sagittarius'],
    'Earth': ['Taurus', 'Virgo', 'Capricorn'],
    'Air': ['Gemini', 'Libra', 'Aquarius'],
    'Water': ['Cancer', 'Scorpio', 'Pisces']
}

# Element compatibility matrix (1.0 = complementary … 0.5 = most different)
ELEMENT_COMPATIBILITY = {
    ('Air', 'Air'): 0.9,
    ('Air', 'Earth'): 0.6,
    ('Air', 'Fire'): 1.0,
    ('Air', 'Water'): 0.6,
    ('Earth', 'Earth'): 0.9,
    ('Earth', 'Fire'): 0.6,
    ('Earth', 'Water'): 1.0,
    ('Fire', 'Fire'): 0.9,
    ('Fire', 'Water'): 0.5,
    ('Water', 'Water'): 0.9,
}

# Modalities
MODALITIES = {
    'Cardinal': ['Aries', 'Cancer', 'Libra', 'Capricorn'],
    'Fixed': ['Taurus', 'Leo', 'Scorpio', 'Aquarius'],
    'Mutable': ['Gemini', 'Virgo', 'Sagittarius', 'Pisces']
}

# Planet weights for synastry scoring
PLANET_WEIGHTS = {
    'Sun': 10, 'Moon': 10, 'Venus': 8, 'Mars': 7,
    'Mercury': 6, 'Jupiter': 5, 'Saturn': 5,
    'Uranus': 3, 'Neptune': 3, 'Pluto': 3
}

# Aspect harmony values
ASPECT_HARMONY = {
    'Conjunction': 8,
    'Trine': 10,
    'Sextile': 7,
    'Square': -4,
    'Opposition': -2
}

# =============================================================================
# PET TYPE DEFINITIONS
# =============================================================================

PET_TYPES = ['cat', 'dog']

# =============================================================================
# CAT BREED DATABASE - 35 Breeds
# =============================================================================

CAT_BREEDS = {
    # --- STREET / COMMON CATS ---
    'Tekir (Tabby)': {
        'description': 'Classic Turkish street cat - independent, street-smart, and resilient survivors',
        'energy_level': 4, 'independence': 5, 'affection': 3, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 5,
        'traits': ['street-smart', 'resilient', 'independent', 'resourceful', 'territorial', 'adaptive'],
        'needs': ['freedom', 'territory_respect', 'patience_in_bonding', 'safe_outdoor_access'],
        'dislikes': ['confinement', 'forced_affection', 'sudden_changes_in_territory']
    },
    'Calico': {
        'description': 'Spirited, sassy, and uniquely colorful with strong personalities',
        'energy_level': 4, 'independence': 4, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['spirited', 'sassy', 'independent', 'strong-willed', 'affectionate_on_own_terms', 'feisty'],
        'needs': ['respect_for_boundaries', 'stimulation', 'choice_in_affection', 'play_variety'],
        'dislikes': ['being_controlled', 'monotony', 'over_handling']
    },
    'Tuxedo': {
        'description': 'Charming, clever, and sociable cats with distinctive black-and-white markings',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['charming', 'clever', 'sociable', 'confident', 'playful', 'expressive'],
        'needs': ['social_interaction', 'mental_stimulation', 'companionship', 'play'],
        'dislikes': ['isolation', 'boredom', 'lack_of_attention']
    },
    'Smoke': {
        'description': 'Mysterious, elegant, and quietly observant with silver-tipped coats',
        'energy_level': 3, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['mysterious', 'observant', 'quiet', 'elegant', 'intuitive', 'selective'],
        'needs': ['quiet_environment', 'patience', 'gentle_approach', 'trust_building'],
        'dislikes': ['loud_environments', 'pushy_people', 'chaos']
    },
    'Tortoiseshell': {
        'description': 'Famously feisty, loyal, and full of personality - known for "tortitude"',
        'energy_level': 4, 'independence': 4, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['feisty', 'loyal', 'opinionated', 'passionate', 'vocal', 'one-person-cat'],
        'needs': ['respect_for_personality', 'one_on_one_bonding', 'stimulation', 'independence'],
        'dislikes': ['being_dismissed', 'forced_socializing', 'routine_disruption']
    },
    'Mixed Breed': {
        'description': 'Unique combinations with diverse personalities - each one is truly one-of-a-kind',
        'energy_level': 3, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 5,
        'traits': ['unique', 'adaptable', 'resilient', 'diverse', 'surprising', 'hardy'],
        'needs': ['individual_understanding', 'patience', 'observation', 'flexible_approach'],
        'dislikes': ['assumptions', 'rigid_expectations']
    },
    'Domestic Shorthair': {
        'description': 'The most common cat worldwide - versatile, easygoing, and endlessly varied',
        'energy_level': 3, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 5,
        'traits': ['versatile', 'hardy', 'adaptable', 'balanced', 'independent', 'varied'],
        'needs': ['basic_care', 'companionship', 'play', 'stable_environment'],
        'dislikes': ['neglect', 'extreme_changes']
    },
    'Domestic Longhair': {
        'description': 'Fluffy, gentle, and varied long-haired cats with diverse personalities',
        'energy_level': 3, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['gentle', 'fluffy', 'varied', 'affectionate', 'calm', 'beautiful'],
        'needs': ['regular_grooming', 'gentle_handling', 'comfortable_environment', 'routine'],
        'dislikes': ['matted_fur', 'rough_handling', 'chaos']
    },
    'Unknown / Stray': {
        'description': 'Street-born survivors with wild wisdom - approach with patience and earn fierce loyalty',
        'energy_level': 4, 'independence': 5, 'affection': 3, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 1,
        'adaptability': 5,
        'traits': ['survivor', 'cautious', 'loyal_once_bonded', 'independent', 'wild_wisdom', 'resilient'],
        'needs': ['patience', 'safe_space', 'time_to_trust', 'no_forced_contact', 'consistent_presence'],
        'dislikes': ['sudden_movements', 'loud_noises', 'being_cornered', 'forced_affection']
    },
    # --- POPULAR PEDIGREE CAT BREEDS ---
    'Persian': {
        'description': 'Gentle, quiet, and sweet-tempered lap cats',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 2,
        'vocalization': 1, 'intelligence': 3, 'grooming_needs': 5, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['calm', 'gentle', 'loyal', 'quiet', 'affectionate', 'routine-loving'],
        'needs': ['peaceful_environment', 'regular_grooming', 'gentle_handling', 'predictable_routine'],
        'dislikes': ['loud_noises', 'chaos', 'rough_play', 'frequent_changes']
    },
    'Maine Coon': {
        'description': 'Gentle giants with dog-like personalities',
        'energy_level': 3, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['friendly', 'intelligent', 'playful', 'loyal', 'sociable', 'adventurous'],
        'needs': ['space_to_explore', 'mental_stimulation', 'interactive_play', 'companionship'],
        'dislikes': ['being_ignored', 'small_spaces', 'lack_of_stimulation']
    },
    'Siamese': {
        'description': 'Vocal, intelligent, and deeply bonded companions',
        'energy_level': 4, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 5, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 3,
        'traits': ['vocal', 'demanding', 'intelligent', 'loyal', 'social', 'curious'],
        'needs': ['constant_attention', 'conversation', 'mental_challenges', 'companionship'],
        'dislikes': ['being_alone', 'being_ignored', 'boredom']
    },
    'British Shorthair': {
        'description': 'Calm, easygoing, and dignified companions',
        'energy_level': 2, 'independence': 4, 'affection': 3, 'playfulness': 2,
        'vocalization': 1, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['dignified', 'calm', 'independent', 'loyal', 'reserved', 'patient'],
        'needs': ['personal_space', 'quiet_environment', 'respect_for_boundaries', 'routine'],
        'dislikes': ['being_picked_up', 'forced_affection', 'chaotic_environments']
    },
    'Ragdoll': {
        'description': 'Docile, affectionate, and relaxed lap cats',
        'energy_level': 2, 'independence': 1, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['docile', 'trusting', 'affectionate', 'relaxed', 'gentle', 'devoted'],
        'needs': ['physical_affection', 'gentle_handling', 'companionship', 'calm_environment'],
        'dislikes': ['rough_handling', 'being_left_alone', 'aggressive_pets']
    },
    'Bengal': {
        'description': 'Athletic, energetic, and wild-looking companions',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 3,
        'traits': ['athletic', 'energetic', 'curious', 'intelligent', 'wild', 'playful'],
        'needs': ['lots_of_exercise', 'climbing_spaces', 'interactive_toys', 'mental_challenges'],
        'dislikes': ['boredom', 'confinement', 'lack_of_activity', 'being_ignored']
    },
    'Abyssinian': {
        'description': 'Active, playful, and highly intelligent explorers',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 2, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['curious', 'active', 'intelligent', 'playful', 'social', 'adventurous'],
        'needs': ['constant_stimulation', 'heights_to_climb', 'interactive_play', 'exploration'],
        'dislikes': ['boredom', 'confinement', 'routine', 'lack_of_attention']
    },
    'Scottish Fold': {
        'description': 'Sweet-tempered, adaptable, and affectionate companions',
        'energy_level': 3, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5,
        'traits': ['sweet', 'adaptable', 'loyal', 'gentle', 'curious', 'affectionate'],
        'needs': ['companionship', 'gentle_play', 'comfortable_environment', 'stability'],
        'dislikes': ['harsh_treatment', 'loneliness', 'chaotic_environments']
    },
    'Sphynx': {
        'description': 'Energetic, affectionate, and attention-seeking extroverts',
        'energy_level': 4, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 3, 'social_with_strangers': 5,
        'adaptability': 4,
        'traits': ['extroverted', 'affectionate', 'playful', 'warm', 'social', 'attention-seeking'],
        'needs': ['warmth', 'constant_attention', 'physical_contact', 'social_interaction'],
        'dislikes': ['cold', 'being_alone', 'being_ignored']
    },
    'Russian Blue': {
        'description': 'Gentle, shy, and devoted one-person cats',
        'energy_level': 3, 'independence': 4, 'affection': 4, 'playfulness': 3,
        'vocalization': 1, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 1,
        'adaptability': 2,
        'traits': ['shy', 'loyal', 'gentle', 'intelligent', 'reserved', 'devoted'],
        'needs': ['quiet_environment', 'routine', 'one_special_person', 'gradual_trust_building'],
        'dislikes': ['strangers', 'loud_noises', 'changes', 'crowded_environments']
    },
    'Burmese': {
        'description': 'People-oriented, playful, and dog-like companions',
        'energy_level': 4, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['social', 'playful', 'loyal', 'energetic', 'affectionate', 'dog-like'],
        'needs': ['human_companionship', 'interactive_play', 'attention', 'mental_stimulation'],
        'dislikes': ['being_alone', 'neglect', 'boredom']
    },
    'Birman': {
        'description': 'Gentle, quiet, and affectionate sacred cats',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['gentle', 'spiritual', 'affectionate', 'quiet', 'devoted', 'peaceful'],
        'needs': ['peaceful_environment', 'gentle_affection', 'spiritual_connection', 'harmony'],
        'dislikes': ['conflict', 'loud_environments', 'rough_handling']
    },
    'Norwegian Forest Cat': {
        'description': 'Independent, athletic, and gentle woodland spirits',
        'energy_level': 3, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['independent', 'athletic', 'gentle', 'patient', 'natural', 'resilient'],
        'needs': ['outdoor_access', 'climbing_opportunities', 'independence', 'nature_connection'],
        'dislikes': ['confinement', 'over-dependence', 'lack_of_vertical_space']
    },
    'Exotic Shorthair': {
        'description': 'Calm, sweet, and easy-going Persian relatives',
        'energy_level': 2, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 1, 'intelligence': 3, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['calm', 'sweet', 'playful', 'affectionate', 'easy-going', 'quiet'],
        'needs': ['peaceful_home', 'regular_affection', 'comfortable_spots', 'routine'],
        'dislikes': ['chaos', 'rough_play', 'sudden_changes']
    },
    'Tonkinese': {
        'description': 'Social, intelligent, and mischievous entertainers',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 5,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['social', 'intelligent', 'mischievous', 'affectionate', 'playful', 'vocal'],
        'needs': ['social_interaction', 'mental_games', 'playtime', 'companionship'],
        'dislikes': ['boredom', 'loneliness', 'being_ignored']
    },
    'Turkish Angora': {
        'description': 'Elegant, playful, and determined natural treasures',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['elegant', 'playful', 'determined', 'intelligent', 'graceful', 'willful'],
        'needs': ['activity', 'appreciation', 'mental_challenges', 'social_interaction'],
        'dislikes': ['being_ignored', 'boredom', 'restrictions']
    },
    'Turkish Van': {
        'description': 'Energetic, water-loving, and fiercely independent Turkish cats',
        'energy_level': 5, 'independence': 4, 'affection': 3, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['energetic', 'water-loving', 'independent', 'athletic', 'loyal', 'bold'],
        'needs': ['water_play', 'space_to_run', 'climbing', 'independence'],
        'dislikes': ['confinement', 'boredom', 'being_held']
    },
    'Bombay': {
        'description': 'Affectionate, playful, and dog-like panther lookalikes',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['affectionate', 'playful', 'intelligent', 'loyal', 'attention-seeking', 'warm'],
        'needs': ['lap_time', 'warmth', 'attention', 'interactive_play'],
        'dislikes': ['cold', 'being_alone', 'lack_of_attention']
    },
    'Devon Rex': {
        'description': 'Pixie-like, playful, and highly social clowns',
        'energy_level': 4, 'independence': 1, 'affection': 5, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5,
        'traits': ['playful', 'mischievous', 'affectionate', 'intelligent', 'clownish', 'social'],
        'needs': ['constant_interaction', 'warmth', 'playmates', 'entertainment'],
        'dislikes': ['boredom', 'cold', 'being_alone']
    },
    'Ragamuffin': {
        'description': 'Docile, patient, and extremely affectionate teddy bears',
        'energy_level': 2, 'independence': 1, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 5,
        'adaptability': 5,
        'traits': ['docile', 'patient', 'affectionate', 'trusting', 'gentle', 'loving'],
        'needs': ['cuddles', 'gentle_handling', 'companionship', 'calm_environment'],
        'dislikes': ['rough_handling', 'loneliness', 'conflict']
    },
    'American Shorthair': {
        'description': 'Easy-going, adaptable, and family-friendly companions',
        'energy_level': 3, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5,
        'traits': ['adaptable', 'friendly', 'independent', 'hardy', 'easy-going', 'balanced'],
        'needs': ['balanced_lifestyle', 'play_and_rest', 'family_interaction', 'stability'],
        'dislikes': ['extremes', 'neglect', 'chaos']
    },
    'Himalayan': {
        'description': 'Sweet, docile, and devoted Persian-Siamese crosses',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 2,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 5, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['sweet', 'docile', 'devoted', 'calm', 'gentle', 'beautiful'],
        'needs': ['grooming_time', 'peaceful_environment', 'gentle_affection', 'routine'],
        'dislikes': ['chaos', 'rough_handling', 'neglected_grooming']
    },
    'Somali': {
        'description': 'Active, intelligent, and fox-like long-haired Abyssinians',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 2, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['active', 'intelligent', 'curious', 'playful', 'fox-like', 'adventurous'],
        'needs': ['mental_stimulation', 'physical_activity', 'exploration', 'interactive_toys'],
        'dislikes': ['boredom', 'confinement', 'routine']
    },
    'Chartreux': {
        'description': 'Quiet, observant, and smiling French companions',
        'energy_level': 3, 'independence': 4, 'affection': 4, 'playfulness': 3,
        'vocalization': 1, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 2,
        'adaptability': 4,
        'traits': ['quiet', 'observant', 'loyal', 'gentle', 'intelligent', 'patient'],
        'needs': ['quiet_appreciation', 'patience', 'gentle_interaction', 'stable_environment'],
        'dislikes': ['loud_environments', 'pushy_behavior', 'forced_interaction']
    },
    'Oriental Shorthair': {
        'description': 'Vocal, intelligent, and extremely social Siamese relatives',
        'energy_level': 4, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 5, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 3,
        'traits': ['vocal', 'intelligent', 'social', 'demanding', 'loyal', 'expressive'],
        'needs': ['constant_attention', 'conversation', 'mental_challenges', 'companionship'],
        'dislikes': ['being_alone', 'being_ignored', 'silence']
    },
    'Cornish Rex': {
        'description': 'Athletic, adventurous, and eternally kitten-like',
        'energy_level': 5, 'independence': 2, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['athletic', 'adventurous', 'playful', 'curious', 'energetic', 'acrobatic'],
        'needs': ['exercise', 'jumping_spaces', 'interactive_play', 'warmth'],
        'dislikes': ['cold', 'boredom', 'lack_of_activity']
    },
    # --- ADDED 2026-12: popular in Türkiye / Europe ---
    'Aegean Cat': {
        'description': 'Sociable, lively island cat from the Aegean coast - curious, playful and happy around water',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['sociable', 'playful', 'curious', 'adaptable', 'water-loving', 'intelligent'],
        'needs': ['interactive_play', 'exploration', 'social_interaction', 'climbing'],
        'dislikes': ['boredom', 'confinement', 'being_ignored']
    },
    'Anatolian Cat': {
        'description': 'Hardy, adaptable shorthair of Anatolia - independent, playful and wonderfully low-fuss',
        'energy_level': 4, 'independence': 4, 'affection': 3, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 5,
        'traits': ['adaptable', 'independent', 'playful', 'curious', 'hardy', 'resourceful'],
        'needs': ['play', 'stimulation', 'freedom', 'safe_outdoor_access'],
        'dislikes': ['confinement', 'monotony', 'forced_affection']
    },
    'Siberian': {
        'description': 'Strong, affectionate forest cat with a thick coat and a playful, dog-like streak',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 4,
        'traits': ['affectionate', 'playful', 'athletic', 'dog-like', 'intelligent', 'loyal'],
        'needs': ['climbing_opportunities', 'regular_grooming', 'interactive_play', 'companionship'],
        'dislikes': ['boredom', 'lack_of_vertical_space', 'being_ignored']
    },
    'British Longhair': {
        'description': 'Calm, plush-coated cousin of the British Shorthair - easygoing and quietly affectionate',
        'energy_level': 2, 'independence': 4, 'affection': 3, 'playfulness': 2,
        'vocalization': 1, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 3,
        'adaptability': 4,
        'traits': ['calm', 'dignified', 'easy-going', 'reserved', 'patient', 'gentle'],
        'needs': ['regular_grooming', 'quiet_environment', 'routine', 'personal_space'],
        'dislikes': ['being_picked_up', 'chaos', 'matted_fur']
    },
    'Egyptian Mau': {
        'description': 'Swift, spotted and sensitive - a loyal cat who bonds closely with their family',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['athletic', 'loyal', 'sensitive', 'playful', 'intelligent', 'selective'],
        'needs': ['physical_activity', 'interactive_toys', 'one_on_one_bonding', 'quiet_environment'],
        'dislikes': ['loud_noises', 'sudden_changes', 'boredom']
    },
    'Korat': {
        'description': 'Gentle silver-blue cat from Thailand - quiet, devoted and happiest close to their person',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 3,
        'traits': ['gentle', 'devoted', 'quiet', 'intelligent', 'loyal', 'sensitive'],
        'needs': ['one_special_person', 'quiet_environment', 'gentle_play', 'routine'],
        'dislikes': ['loud_noises', 'chaos', 'being_alone']
    },
    'Ocicat': {
        'description': 'Wild-looking but people-loving spotted cat - outgoing, quick to learn and full of energy',
        'energy_level': 5, 'independence': 2, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 5,
        'adaptability': 4,
        'traits': ['outgoing', 'athletic', 'social', 'playful', 'intelligent', 'confident'],
        'needs': ['interactive_play', 'mental_challenges', 'companionship', 'climbing'],
        'dislikes': ['being_alone', 'boredom', 'lack_of_activity']
    },
}

# =============================================================================
# DOG BREED DATABASE - 35 Breeds
# =============================================================================

DOG_BREEDS = {
    # --- COMMON / MIXED DOGS ---
    'Mixed Breed Dog': {
        'description': 'Unique combinations with diverse personalities - often wonderfully adaptable',
        'energy_level': 3, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5, 'trainability': 4,
        'traits': ['unique', 'adaptable', 'resilient', 'loyal', 'surprising', 'hardy'],
        'needs': ['individual_understanding', 'exercise', 'companionship', 'consistent_training'],
        'dislikes': ['assumptions', 'neglect', 'inconsistency']
    },
    'Street Dog / Stray': {
        'description': 'Street-born survivors with wild wisdom - loyal once trust is earned',
        'energy_level': 4, 'independence': 5, 'affection': 3, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 5, 'trainability': 3,
        'traits': ['survivor', 'cautious', 'loyal_once_bonded', 'independent', 'street-smart', 'resilient'],
        'needs': ['patience', 'safe_space', 'time_to_trust', 'consistent_routine', 'secure_territory'],
        'dislikes': ['sudden_movements', 'loud_noises', 'being_cornered', 'forced_interaction']
    },
    # --- SMALL BREEDS ---
    'Chihuahua': {
        'description': 'Tiny but mighty - loyal, sassy, and fiercely devoted to their person',
        'energy_level': 4, 'independence': 3, 'affection': 5, 'playfulness': 4,
        'vocalization': 5, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 3,
        'traits': ['bold', 'loyal', 'sassy', 'alert', 'devoted', 'feisty'],
        'needs': ['warmth', 'protection', 'one_special_person', 'gentle_handling'],
        'dislikes': ['cold', 'rough_handling', 'being_ignored', 'strangers']
    },
    'French Bulldog': {
        'description': 'Playful, adaptable, and affectionate companions with big personalities',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5, 'trainability': 3,
        'traits': ['playful', 'adaptable', 'affectionate', 'charming', 'easygoing', 'comical'],
        'needs': ['companionship', 'moderate_exercise', 'cool_temperatures', 'attention'],
        'dislikes': ['heat', 'excessive_exercise', 'being_alone', 'rough_play']
    },
    'Pomeranian': {
        'description': 'Fluffy, spirited, and boldly confident little lions',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 5, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 3,
        'adaptability': 4, 'trainability': 4,
        'traits': ['bold', 'spirited', 'intelligent', 'alert', 'confident', 'extroverted'],
        'needs': ['regular_grooming', 'mental_stimulation', 'socialization', 'attention'],
        'dislikes': ['being_ignored', 'rough_handling', 'boredom']
    },
    'Yorkshire Terrier': {
        'description': 'Elegant, feisty, and surprisingly brave for their size',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 3,
        'adaptability': 4, 'trainability': 4,
        'traits': ['feisty', 'brave', 'elegant', 'spirited', 'affectionate', 'terrier-tenacity'],
        'needs': ['grooming', 'exercise', 'mental_challenges', 'companionship'],
        'dislikes': ['rough_children', 'boredom', 'being_underestimated']
    },
    'Shih Tzu': {
        'description': 'Affectionate, outgoing, and born to be pampered',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 3, 'grooming_needs': 5, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 3,
        'traits': ['affectionate', 'outgoing', 'gentle', 'playful', 'trusting', 'loyal'],
        'needs': ['grooming', 'companionship', 'gentle_exercise', 'attention'],
        'dislikes': ['rough_handling', 'being_alone', 'extreme_temperatures']
    },
    'Dachshund': {
        'description': 'Curious, brave, and surprisingly stubborn little hounds',
        'energy_level': 3, 'independence': 4, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 3,
        'adaptability': 4, 'trainability': 3,
        'traits': ['curious', 'brave', 'stubborn', 'clever', 'devoted', 'bold'],
        'needs': ['gentle_handling', 'mental_stimulation', 'moderate_exercise', 'patience_in_training'],
        'dislikes': ['jumping', 'being_ignored', 'repetitive_commands']
    },
    'Pug': {
        'description': 'Charming, mischievous, and loving clowns',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 5,
        'adaptability': 5, 'trainability': 3,
        'traits': ['charming', 'mischievous', 'loving', 'sociable', 'playful', 'even-tempered'],
        'needs': ['companionship', 'cool_temperatures', 'moderate_exercise', 'wrinkle_care'],
        'dislikes': ['heat', 'excessive_exercise', 'being_alone']
    },
    # --- MEDIUM BREEDS ---
    'Beagle': {
        'description': 'Friendly, curious, and scent-driven explorers',
        'energy_level': 4, 'independence': 3, 'affection': 5, 'playfulness': 5,
        'vocalization': 5, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 5,
        'adaptability': 4, 'trainability': 3,
        'traits': ['friendly', 'curious', 'merry', 'determined', 'gentle', 'pack-oriented'],
        'needs': ['scent_games', 'secure_yard', 'companionship', 'patient_training'],
        'dislikes': ['being_alone', 'boredom', 'harsh_training']
    },
    'Cocker Spaniel': {
        'description': 'Happy, gentle, and eager to please family dogs',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 5,
        'traits': ['happy', 'gentle', 'eager_to_please', 'trusting', 'playful', 'sensitive'],
        'needs': ['grooming', 'exercise', 'positive_training', 'family_time'],
        'dislikes': ['harsh_treatment', 'neglect', 'rough_play']
    },
    'Border Collie': {
        'description': 'Brilliant, energetic, and workaholic herders',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 3, 'trainability': 5,
        'traits': ['brilliant', 'energetic', 'intense', 'loyal', 'workaholic', 'responsive'],
        'needs': ['job_to_do', 'intense_exercise', 'mental_challenges', 'training_goals'],
        'dislikes': ['boredom', 'being_idle', 'lack_of_purpose']
    },
    'Australian Shepherd': {
        'description': 'Smart, work-oriented, and exuberant herders',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 3, 'trainability': 5,
        'traits': ['smart', 'exuberant', 'work-oriented', 'loyal', 'protective', 'athletic'],
        'needs': ['active_lifestyle', 'job_to_do', 'mental_stimulation', 'space_to_run'],
        'dislikes': ['boredom', 'inactivity', 'being_cooped_up']
    },
    'Bulldog (English)': {
        'description': 'Calm, courageous, and friendly couch potatoes',
        'energy_level': 2, 'independence': 3, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 5, 'trainability': 3,
        'traits': ['calm', 'courageous', 'friendly', 'dignified', 'stubborn', 'loyal'],
        'needs': ['cool_environment', 'moderate_exercise', 'wrinkle_care', 'companionship'],
        'dislikes': ['heat', 'excessive_exercise', 'rough_play']
    },
    'Boxer': {
        'description': 'Fun-loving, loyal, and eternally puppy-like athletes',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 4,
        'traits': ['fun-loving', 'loyal', 'playful', 'patient', 'protective', 'energetic'],
        'needs': ['exercise', 'family_time', 'mental_stimulation', 'consistent_training'],
        'dislikes': ['being_alone', 'harsh_treatment', 'extreme_temperatures']
    },
    # --- LARGE BREEDS ---
    'Golden Retriever': {
        'description': 'Friendly, reliable, and devoted family companions',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 5,
        'vocalization': 2, 'intelligence': 5, 'grooming_needs': 4, 'social_with_strangers': 5,
        'adaptability': 5, 'trainability': 5,
        'traits': ['friendly', 'reliable', 'devoted', 'intelligent', 'eager_to_please', 'gentle'],
        'needs': ['exercise', 'swimming', 'family_involvement', 'mental_challenges'],
        'dislikes': ['being_alone', 'inactivity', 'harsh_training']
    },
    'Labrador Retriever': {
        'description': 'Outgoing, active, and friendly all-around family dogs',
        'energy_level': 5, 'independence': 2, 'affection': 5, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 5,
        'adaptability': 5, 'trainability': 5,
        'traits': ['outgoing', 'active', 'friendly', 'trusting', 'gentle', 'athletic'],
        'needs': ['lots_of_exercise', 'swimming', 'retrieving_games', 'family_time'],
        'dislikes': ['boredom', 'being_alone', 'lack_of_activity']
    },
    'German Shepherd': {
        'description': 'Loyal, confident, and courageous working dogs',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 5,
        'traits': ['loyal', 'confident', 'courageous', 'smart', 'protective', 'versatile'],
        'needs': ['job_to_do', 'exercise', 'mental_stimulation', 'family_bonding'],
        'dislikes': ['being_idle', 'isolation', 'inconsistent_leadership']
    },
    'Rottweiler': {
        'description': 'Loyal, confident, and powerful guardians with a gentle side',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 2,
        'adaptability': 3, 'trainability': 4,
        'traits': ['loyal', 'confident', 'powerful', 'calm', 'protective', 'devoted'],
        'needs': ['early_socialization', 'consistent_training', 'exercise', 'family_bonding'],
        'dislikes': ['harsh_treatment', 'isolation', 'lack_of_leadership']
    },
    'Doberman Pinscher': {
        'description': 'Loyal, fearless, and elegant athletic companions',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 5,
        'traits': ['loyal', 'fearless', 'elegant', 'alert', 'intelligent', 'athletic'],
        'needs': ['exercise', 'mental_challenges', 'close_bonding', 'consistent_training'],
        'dislikes': ['boredom', 'isolation', 'cold_weather']
    },
    'Great Dane': {
        'description': 'Gentle giants - friendly, dependable, and patient',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 4,
        'traits': ['gentle', 'friendly', 'dependable', 'patient', 'moderate_energy', 'sweet'],
        'needs': ['space', 'moderate_exercise', 'soft_bedding', 'companionship'],
        'dislikes': ['rough_play', 'small_spaces', 'being_alone']
    },
    'Siberian Husky': {
        'description': 'Outgoing, mischievous, and free-spirited adventurers',
        'energy_level': 5, 'independence': 5, 'affection': 4, 'playfulness': 5,
        'vocalization': 5, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 3, 'trainability': 2,
        'traits': ['outgoing', 'mischievous', 'free-spirited', 'friendly', 'adventurous', 'pack-oriented'],
        'needs': ['lots_of_exercise', 'secure_fencing', 'pack_companionship', 'cool_climate'],
        'dislikes': ['heat', 'being_alone', 'confinement', 'boredom']
    },
    'Alaskan Malamute': {
        'description': 'Powerful, independent, and loyal pack workers',
        'energy_level': 4, 'independence': 4, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 3,
        'adaptability': 3, 'trainability': 3,
        'traits': ['powerful', 'independent', 'loyal', 'dignified', 'hardworking', 'pack-oriented'],
        'needs': ['heavy_exercise', 'cool_climate', 'strong_leadership', 'job_to_do'],
        'dislikes': ['heat', 'small_spaces', 'weak_leadership']
    },
    'Bernese Mountain Dog': {
        'description': 'Good-natured, calm, and strong family dogs',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 4,
        'traits': ['good-natured', 'calm', 'strong', 'affectionate', 'loyal', 'versatile'],
        'needs': ['moderate_exercise', 'cool_climate', 'family_time', 'grooming'],
        'dislikes': ['heat', 'being_alone', 'rough_treatment']
    },
    'Saint Bernard': {
        'description': 'Gentle giants known for patience and watchful care',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 3, 'trainability': 3,
        'traits': ['gentle', 'patient', 'watchful', 'friendly', 'calm', 'loyal'],
        'needs': ['cool_climate', 'space', 'moderate_exercise', 'family_time'],
        'dislikes': ['heat', 'rough_handling', 'small_spaces']
    },
    'Standard Poodle': {
        'description': 'Intelligent, active, and elegant athletes',
        'energy_level': 4, 'independence': 2, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 5, 'social_with_strangers': 3,
        'adaptability': 5, 'trainability': 5,
        'traits': ['intelligent', 'active', 'elegant', 'proud', 'athletic', 'eager_to_please'],
        'needs': ['mental_stimulation', 'regular_grooming', 'exercise', 'training_challenges'],
        'dislikes': ['boredom', 'isolation', 'lack_of_grooming']
    },
    # --- TERRIERS ---
    'Jack Russell Terrier': {
        'description': 'Fearless, energetic, and clever little hunters',
        'energy_level': 5, 'independence': 4, 'affection': 4, 'playfulness': 5,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 4, 'trainability': 3,
        'traits': ['fearless', 'energetic', 'clever', 'athletic', 'bold', 'terrier-tenacity'],
        'needs': ['lots_of_exercise', 'mental_challenges', 'secure_yard', 'firm_training'],
        'dislikes': ['boredom', 'being_cooped_up', 'small_pets']
    },
    'Bull Terrier': {
        'description': 'Playful, charming, and mischievous clowns',
        'energy_level': 4, 'independence': 3, 'affection': 5, 'playfulness': 5,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 3,
        'traits': ['playful', 'charming', 'mischievous', 'courageous', 'sweet', 'active'],
        'needs': ['exercise', 'companionship', 'firm_but_fair_training', 'supervision'],
        'dislikes': ['boredom', 'being_alone', 'rough_treatment']
    },
    'Scottish Terrier': {
        'description': 'Independent, confident, and dignified little warriors',
        'energy_level': 3, 'independence': 5, 'affection': 3, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 3,
        'traits': ['independent', 'confident', 'dignified', 'spirited', 'loyal', 'alert'],
        'needs': ['respect', 'moderate_exercise', 'grooming', 'patient_training'],
        'dislikes': ['being_pushed', 'rough_handling', 'disrespect']
    },
    'West Highland White Terrier': {
        'description': 'Friendly, confident, and entertaining little companions',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 4,
        'traits': ['friendly', 'confident', 'entertaining', 'alert', 'hardy', 'cheerful'],
        'needs': ['exercise', 'grooming', 'mental_stimulation', 'companionship'],
        'dislikes': ['rough_handling', 'boredom', 'isolation']
    },
    # --- WORKING / UTILITY ---
    'Akita': {
        'description': 'Dignified, courageous, and profoundly loyal guardians',
        'energy_level': 3, 'independence': 5, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 4, 'social_with_strangers': 1,
        'adaptability': 3, 'trainability': 3,
        'traits': ['dignified', 'courageous', 'loyal', 'independent', 'powerful', 'quiet'],
        'needs': ['experienced_owner', 'early_socialization', 'secure_fencing', 'respect'],
        'dislikes': ['other_dogs_same_sex', 'strangers', 'disrespect']
    },
    'Shiba Inu': {
        'description': 'Alert, active, and cat-like independent spirits',
        'energy_level': 4, 'independence': 5, 'affection': 3, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 3, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 2,
        'traits': ['alert', 'active', 'independent', 'bold', 'spirited', 'cat-like'],
        'needs': ['secure_yard', 'mental_stimulation', 'patient_training', 'exercise'],
        'dislikes': ['forced_affection', 'other_dogs', 'being_controlled']
    },
    'Corgi (Pembroke Welsh)': {
        'description': 'Smart, alert, and affectionate herding dwarfs',
        'energy_level': 4, 'independence': 3, 'affection': 5, 'playfulness': 5,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 5,
        'traits': ['smart', 'alert', 'affectionate', 'bold', 'athletic', 'herding_instinct'],
        'needs': ['exercise', 'mental_challenges', 'interactive_play', 'gentle_handling'],
        'dislikes': ['boredom', 'being_ignored', 'rough_play']
    },
    'Cavalier King Charles Spaniel': {
        'description': 'Gentle, graceful, and affectionate lap dogs',
        'energy_level': 3, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 2, 'intelligence': 3, 'grooming_needs': 4, 'social_with_strangers': 5,
        'adaptability': 5, 'trainability': 4,
        'traits': ['gentle', 'graceful', 'affectionate', 'sociable', 'adaptable', 'sweet'],
        'needs': ['companionship', 'gentle_exercise', 'grooming', 'affection'],
        'dislikes': ['being_alone', 'rough_handling', 'cold']
    },
    'Miniature Schnauzer': {
        'description': 'Friendly, smart, and obedient companions',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 4, 'social_with_strangers': 3,
        'adaptability': 5, 'trainability': 5,
        'traits': ['friendly', 'smart', 'obedient', 'alert', 'spirited', 'adaptable'],
        'needs': ['exercise', 'grooming', 'mental_stimulation', 'companionship'],
        'dislikes': ['boredom', 'being_ignored', 'rough_handling']
    },
    # --- ADDED 2026-12: popular in Türkiye / Europe ---
    'Dalmatian': {
        'description': 'Athletic, outgoing and famously spotted - a sociable runner who loves a busy day with their people',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 4,
        'adaptability': 3, 'trainability': 4,
        'traits': ['athletic', 'energetic', 'friendly', 'playful', 'loyal', 'sociable'],
        'needs': ['lots_of_exercise', 'space_to_run', 'mental_stimulation', 'family_time'],
        'dislikes': ['boredom', 'being_alone', 'inactivity']
    },
    'Kangal (Anatolian Shepherd)': {
        'description': 'Calm, watchful flock guardian from Anatolia - independent, devoted to their family and steady under pressure',
        'energy_level': 3, 'independence': 5, 'affection': 3, 'playfulness': 2,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 2, 'social_with_strangers': 1,
        'adaptability': 3, 'trainability': 2,
        'traits': ['protective', 'watchful', 'calm', 'loyal', 'independent', 'dignified'],
        'needs': ['space', 'secure_territory', 'experienced_owner', 'early_socialization'],
        'dislikes': ['confinement', 'small_spaces', 'harsh_treatment']
    },
    'Maltese': {
        'description': 'Gentle, cheerful little companion with a silky white coat and a big wish to be close to you',
        'energy_level': 3, 'independence': 1, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 4,
        'adaptability': 5, 'trainability': 4,
        'traits': ['gentle', 'playful', 'affectionate', 'cheerful', 'charming', 'devoted'],
        'needs': ['companionship', 'regular_grooming', 'gentle_play', 'attention'],
        'dislikes': ['being_alone', 'rough_handling', 'cold']
    },
    'Cane Corso': {
        'description': 'Confident, calm Italian guardian - affectionate with family and quietly watchful with strangers',
        'energy_level': 4, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 1,
        'adaptability': 3, 'trainability': 4,
        'traits': ['confident', 'protective', 'loyal', 'calm', 'intelligent', 'powerful'],
        'needs': ['consistent_training', 'early_socialization', 'exercise', 'family_bonding'],
        'dislikes': ['isolation', 'harsh_treatment', 'lack_of_leadership']
    },
    'Bichon Frise': {
        'description': 'Merry, fluffy and sociable - a cheerful companion who greets everyone like a friend',
        'energy_level': 3, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 5,
        'adaptability': 5, 'trainability': 4,
        'traits': ['merry', 'cheerful', 'playful', 'affectionate', 'gentle', 'sociable'],
        'needs': ['regular_grooming', 'companionship', 'play', 'attention'],
        'dislikes': ['being_alone', 'boredom', 'rough_play']
    },
    'Toy / Miniature Poodle': {
        'description': 'Bright, lively and eager to learn - a small poodle with a big love of games and people',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 5, 'social_with_strangers': 3,
        'adaptability': 5, 'trainability': 5,
        'traits': ['intelligent', 'active', 'playful', 'eager_to_please', 'alert', 'elegant'],
        'needs': ['mental_stimulation', 'regular_grooming', 'playtime', 'companionship'],
        'dislikes': ['being_alone', 'boredom', 'lack_of_grooming']
    },
    'Belgian Malinois': {
        'description': 'Intense, quick and devoted working dog who loves a job and daily training together',
        'energy_level': 5, 'independence': 3, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 2, 'social_with_strangers': 2,
        'adaptability': 3, 'trainability': 5,
        'traits': ['intense', 'athletic', 'loyal', 'responsive', 'work-oriented', 'alert'],
        'needs': ['job_to_do', 'intense_exercise', 'training_goals', 'mental_challenges'],
        'dislikes': ['being_idle', 'boredom', 'lack_of_purpose']
    },
    'Shetland Sheepdog': {
        'description': 'Sensitive, bright herding companion - gentle with family, a little reserved with strangers',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 5, 'grooming_needs': 4, 'social_with_strangers': 2,
        'adaptability': 4, 'trainability': 5,
        'traits': ['sensitive', 'intelligent', 'gentle', 'loyal', 'alert', 'responsive'],
        'needs': ['mental_stimulation', 'regular_grooming', 'positive_training', 'companionship'],
        'dislikes': ['harsh_training', 'being_alone', 'loud_noises']
    },
    'Vizsla': {
        'description': 'Affectionate, athletic Hungarian pointer - a close companion who loves running and cuddling equally',
        'energy_level': 5, 'independence': 1, 'affection': 5, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 4,
        'adaptability': 3, 'trainability': 5,
        'traits': ['affectionate', 'athletic', 'energetic', 'gentle', 'loyal', 'sensitive'],
        'needs': ['lots_of_exercise', 'companionship', 'space_to_run', 'physical_affection'],
        'dislikes': ['being_alone', 'inactivity', 'harsh_training']
    },
    'Weimaraner': {
        'description': 'Graceful, energetic hunting companion who wants to be part of everything the family does',
        'energy_level': 5, 'independence': 2, 'affection': 4, 'playfulness': 4,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 3,
        'adaptability': 3, 'trainability': 4,
        'traits': ['energetic', 'athletic', 'loyal', 'intelligent', 'graceful', 'alert'],
        'needs': ['lots_of_exercise', 'companionship', 'mental_challenges', 'space_to_run'],
        'dislikes': ['being_alone', 'boredom', 'confinement']
    },
    'Samoyed': {
        'description': 'Smiling, friendly Arctic spitz - sociable, talkative and happiest in a busy family',
        'energy_level': 4, 'independence': 3, 'affection': 5, 'playfulness': 5,
        'vocalization': 5, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 5,
        'adaptability': 3, 'trainability': 3,
        'traits': ['friendly', 'playful', 'sociable', 'cheerful', 'vocal', 'gentle'],
        'needs': ['exercise', 'grooming', 'companionship', 'cool_climate'],
        'dislikes': ['being_alone', 'heat', 'boredom']
    },
    'Basset Hound': {
        'description': 'Easygoing, gentle scent hound with a famous nose and a relaxed, friendly nature',
        'energy_level': 2, 'independence': 3, 'affection': 4, 'playfulness': 3,
        'vocalization': 4, 'intelligence': 3, 'grooming_needs': 2, 'social_with_strangers': 5,
        'adaptability': 4, 'trainability': 2,
        'traits': ['easygoing', 'gentle', 'friendly', 'patient', 'stubborn', 'loyal'],
        'needs': ['scent_games', 'moderate_exercise', 'companionship', 'patient_training'],
        'dislikes': ['being_alone', 'harsh_training', 'boredom']
    },
    'Newfoundland': {
        'description': 'Sweet-natured, patient gentle giant who loves water and family life',
        'energy_level': 2, 'independence': 2, 'affection': 5, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 5, 'social_with_strangers': 4,
        'adaptability': 4, 'trainability': 4,
        'traits': ['sweet', 'gentle', 'patient', 'devoted', 'calm', 'water-loving'],
        'needs': ['swimming', 'grooming', 'family_time', 'space'],
        'dislikes': ['heat', 'being_alone', 'small_spaces']
    },
    'Papillon': {
        'description': 'Bright, butterfly-eared little athlete - curious, quick to learn and full of fun',
        'energy_level': 4, 'independence': 2, 'affection': 4, 'playfulness': 5,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 3, 'social_with_strangers': 4,
        'adaptability': 5, 'trainability': 5,
        'traits': ['intelligent', 'playful', 'alert', 'friendly', 'curious', 'active'],
        'needs': ['mental_stimulation', 'interactive_play', 'companionship', 'training_challenges'],
        'dislikes': ['boredom', 'being_alone', 'rough_handling']
    },
    # --- INDIAN BREEDS ---
    'Indian Spitz': {
        'description': 'Cheerful, alert little watchdog from India - affectionate with family, quick to learn and always ready to sound a friendly alarm',
        'energy_level': 4, 'independence': 2, 'affection': 5, 'playfulness': 4,
        'vocalization': 4, 'intelligence': 4, 'grooming_needs': 3, 'social_with_strangers': 3,
        'adaptability': 5, 'trainability': 4,
        'traits': ['cheerful', 'alert', 'affectionate', 'playful', 'loyal', 'quick-witted'],
        'needs': ['companionship', 'exercise', 'mental_stimulation', 'consistent_training'],
        'dislikes': ['being_alone', 'boredom', 'rough_handling']
    },
    'Indian Pariah Dog (Indie)': {
        'description': "India's ancient native dog - clever, alert and deeply loyal once trust is earned, with a calm, self-reliant streak",
        'energy_level': 4, 'independence': 4, 'affection': 4, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 5, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 5, 'trainability': 3,
        'traits': ['intelligent', 'alert', 'loyal', 'independent', 'resilient', 'calm'],
        'needs': ['exercise', 'time_to_trust', 'consistent_routine', 'mental_stimulation'],
        'dislikes': ['confinement', 'harsh_treatment', 'boredom']
    },
    'Rajapalayam': {
        'description': 'Graceful white guardian hound from Tamil Nadu - devoted to their family, reserved with strangers and happiest with room to run',
        'energy_level': 4, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 3, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 1,
        'adaptability': 3, 'trainability': 3,
        'traits': ['loyal', 'protective', 'dignified', 'athletic', 'reserved', 'watchful'],
        'needs': ['space', 'exercise', 'early_socialization', 'experienced_owner'],
        'dislikes': ['confinement', 'harsh_treatment', 'strangers']
    },
    'Mudhol Hound': {
        'description': 'Lean, swift sighthound from the Deccan - gentle and dignified at home, quietly independent and built to run',
        'energy_level': 5, 'independence': 4, 'affection': 3, 'playfulness': 3,
        'vocalization': 2, 'intelligence': 4, 'grooming_needs': 1, 'social_with_strangers': 2,
        'adaptability': 3, 'trainability': 3,
        'traits': ['swift', 'graceful', 'gentle', 'dignified', 'independent', 'athletic'],
        'needs': ['space_to_run', 'lots_of_exercise', 'gentle_handling', 'early_socialization'],
        'dislikes': ['confinement', 'cold', 'harsh_treatment']
    },
}

# =============================================================================
# BIRTH MONTH INFLUENCES (applies to all pets)
# =============================================================================

BIRTH_MONTH_INFLUENCES = {
    1: {
        'sun_sign_range': ('Capricorn', 'Aquarius'),
        'energy_modifier': -0.5,
        'traits': ['resilient', 'determined', 'independent'],
        'health_considerations': ['enjoys an extra-cosy resting spot on cold days', 'often loves warm, quiet indoor games'],
        'personality_notes': 'Pets born in January often develop strong survival instincts and can be more independent.'
    },
    2: {
        'sun_sign_range': ('Aquarius', 'Pisces'),
        'energy_modifier': 0,
        'traits': ['intuitive', 'unique', 'sensitive'],
        'health_considerations': ['notices small changes in the home - keep routines gentle'],
        'personality_notes': 'February pets often have unique personalities and strong intuition.'
    },
    3: {
        'sun_sign_range': ('Pisces', 'Aries'),
        'energy_modifier': 0.5,
        'traits': ['adaptable', 'dreamy', 'emerging energy'],
        'health_considerations': ['loves new spring smells - a sniffing walk or a window perch is a treat'],
        'personality_notes': 'March pets show increasing energy as spring arrives, often very adaptable.'
    },
    4: {
        'sun_sign_range': ('Aries', 'Taurus'),
        'energy_modifier': 1.0,
        'traits': ['energetic', 'pioneering', 'playful'],
        'health_considerations': ['lively spring energy', 'loves early outdoor adventures'],
        'personality_notes': 'April pets are often highly energetic and pioneering, born at optimal time.'
    },
    5: {
        'sun_sign_range': ('Taurus', 'Gemini'),
        'energy_modifier': 1.0,
        'traits': ['socialized', 'curious', 'grounded'],
        'health_considerations': ['born in a lively, social season', 'enjoys meeting new friends at their own pace'],
        'personality_notes': 'May pets benefit from peak socialization season, often well-adjusted.'
    },
    6: {
        'sun_sign_range': ('Gemini', 'Cancer'),
        'energy_modifier': 1.0,
        'traits': ['communicative', 'nurturing', 'playful'],
        'health_considerations': ['loves sunny spots and time outdoors', 'enjoys long, bright evenings'],
        'personality_notes': 'June pets are often very social and communicative with excellent early development.'
    },
    7: {
        'sun_sign_range': ('Cancer', 'Leo'),
        'energy_modifier': 0.5,
        'traits': ['confident', 'warm', 'protective'],
        'health_considerations': ['enjoys a cool, shady place to rest on hot days'],
        'personality_notes': 'July pets often develop confident, warm personalities with protective instincts.'
    },
    8: {
        'sun_sign_range': ('Leo', 'Virgo'),
        'energy_modifier': 0.5,
        'traits': ['regal', 'attentive', 'dignified'],
        'health_considerations': ['appreciates cool resting spots and calm midday hours'],
        'personality_notes': 'August pets often have regal bearing with attention to their environment.'
    },
    9: {
        'sun_sign_range': ('Virgo', 'Libra'),
        'energy_modifier': 0.5,
        'traits': ['balanced', 'social', 'discerning'],
        'health_considerations': ['settles easily into calm routines'],
        'personality_notes': 'September pets often show balanced temperaments and social grace.'
    },
    10: {
        'sun_sign_range': ('Libra', 'Scorpio'),
        'energy_modifier': 0,
        'traits': ['mysterious', 'intense', 'charming'],
        'health_considerations': ['loves cosy hideaways as the days get shorter'],
        'personality_notes': 'October pets often have mysterious, intense personalities with depth.'
    },
    11: {
        'sun_sign_range': ('Scorpio', 'Sagittarius'),
        'energy_modifier': -0.5,
        'traits': ['deep', 'adventurous', 'resilient'],
        'health_considerations': ['enjoys warm blankets and indoor play as winter nears'],
        'personality_notes': 'November pets develop deep bonds and resilient spirits.'
    },
    12: {
        'sun_sign_range': ('Sagittarius', 'Capricorn'),
        'energy_modifier': -0.5,
        'traits': ['philosophical', 'determined', 'wise'],
        'health_considerations': ['loves a snug winter den and slow, cosy evenings'],
        'personality_notes': 'December pets often have wise, old-soul personalities.'
    }
}

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_element_for_sign(sign: str) -> str:
    for element, signs in ELEMENTS.items():
        if sign in signs:
            return element
    return 'Unknown'

def get_modality_for_sign(sign: str) -> str:
    for modality, signs in MODALITIES.items():
        if sign in signs:
            return modality
    return 'Unknown'

def get_sign_from_longitude(longitude: float) -> Tuple[str, float]:
    sign_index = int(longitude / 30)
    degree_in_sign = longitude % 30
    return SIGNS[sign_index % 12], degree_in_sign

def calculate_sun_sign(birth_month: int, birth_day: int = 15, birth_year: int = 2020) -> str:
    """Sun sign from the ephemeris (pet_model.western), never a fixed date
    table: the Sun's ingress day moves by a day between years."""
    return pm.western(birth_year, birth_month, birth_day)["sun_signs"][0]


# ─── Pet birth input validation ──────────────────────────────────────
MIN_PET_BIRTH_YEAR = 1980


class PetInputError(ValueError):
    """Invalid pet birth data. `key`/`kw` select the localized message."""

    def __init__(self, key: str, en: str, **kw):
        super().__init__(en)
        self.key, self.en, self.kw = key, en, kw

    def message(self, lang: str = None) -> str:
        lang = lang or current_lang()
        if self.key in pi.TXT:
            kw = dict(self.kw)
            if 'what' in kw and kw['what'] in pi.NEED_WHAT:
                kw['what'] = pi.NEED_WHAT[kw['what']].get(lang, pi.NEED_WHAT[kw['what']]['en'])
            return pi.say(lang, self.key, **kw)
        return tx(lang, self.key, self.en, **self.kw)


def validate_pet_birth(birth_month, birth_year, birth_day=None, today=None) -> None:
    """Raise PetInputError unless month 1–12, the day exists in that month,
    the year is between MIN_PET_BIRTH_YEAR and this year, and the date is
    not in the future."""
    import calendar
    from datetime import date as _date
    today = today or _date.today()
    if birth_year is None:
        raise PetInputError('err_missing', "Missing required field: birth_year.", field='birth_year')
    if birth_month is None:
        raise PetInputError('err_missing', "Missing required field: birth_month.", field='birth_month')
    if not isinstance(birth_month, int) or not 1 <= birth_month <= 12:
        raise PetInputError('err_month', "Month must be 1-12")
    if not isinstance(birth_year, int) or not MIN_PET_BIRTH_YEAR <= birth_year <= today.year:
        raise PetInputError('err_year', f"Birth year must be between {MIN_PET_BIRTH_YEAR} and {today.year}.",
                            min=MIN_PET_BIRTH_YEAR, max=today.year)
    if birth_day is not None:
        last = calendar.monthrange(birth_year, birth_month)[1]
        if not isinstance(birth_day, int) or not 1 <= birth_day <= last:
            raise PetInputError('err_day', f"Day {birth_day} doesn't exist in that month.", day=birth_day)
        if _date(birth_year, birth_month, birth_day) > today:
            raise PetInputError('err_future', "The birth date can't be in the future.")
    elif (birth_year, birth_month) > (today.year, today.month):
        raise PetInputError('err_future', "The birth date can't be in the future.")


PRECISIONS = ('exact', 'month', 'season', 'year', 'unknown')
SEASON_MONTHS = {'spring': (3, 4, 5), 'summer': (6, 7, 8), 'autumn': (9, 10, 11), 'winter': (12, 1, 2)}
_SOUTH = {'spring': 'autumn', 'summer': 'winter', 'autumn': 'spring', 'winter': 'summer'}
YEARLESS_SUN_YEAR = 2020     # Sun ingress days barely move between years


def _parse_partial_date(text):
    """'YYYY-MM-DD' | 'YYYY-MM' | 'YYYY' → (year, month|None, day|None)."""
    import re
    m = re.fullmatch(r"\s*(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?\s*", str(text))
    if not m:
        raise PetInputError('err_date_format', "We couldn't read that date. Use YYYY-MM-DD (or YYYY-MM, or YYYY).")
    y, mo, d = (int(g) if g else None for g in m.groups())
    return y, mo, d


def _month_last_day(y: int, m: int):
    import calendar
    from datetime import date as _date
    return _date(y, m, calendar.monthrange(y, m)[1])


def normalize_birth(*, birth_date=None, birth_year=None, birth_month=None, birth_day=None,
                    precision=None, season=None, latitude=None, today=None) -> Dict:
    """One description of what is known about a pet's birth.

    Old requests (birth_year / birth_month / birth_day) keep working: the
    precision is inferred (day → exact, month → month, year → year, nothing →
    unknown). `birth_date` may be 'YYYY-MM-DD', 'YYYY-MM' or 'YYYY'.
    Returns {'precision', 'year', 'month', 'day', 'season', 'start', 'end'}
    where start/end is the date window the birth can fall in (None if unknown;
    the end is clamped to today)."""
    from datetime import date as _date
    today = today or _date.today()
    if birth_date:
        y, mo, d = _parse_partial_date(birth_date)
        birth_year = birth_year if birth_year is not None else y
        birth_month = birth_month if birth_month is not None else mo
        birth_day = birth_day or d
    birth_day = birth_day or None
    if precision is not None:
        precision = str(precision).strip().lower()
        if precision not in PRECISIONS:
            raise PetInputError('err_precision', "birth_date_precision must be one of: exact, month, season, year, unknown.")
    elif season:
        precision = 'season'
    elif birth_day and birth_month is not None and birth_year is not None:
        precision = 'exact'
    elif birth_month is not None:
        precision = 'month'
    elif birth_year is not None:
        precision = 'year'
    else:
        precision = 'unknown'
    for v, field in ((birth_year, 'birth_year'), (birth_month, 'birth_month'), (birth_day, 'birth_day')):
        if v is not None and not isinstance(v, int):
            raise PetInputError('err_date_format', "We couldn't read that date. Use YYYY-MM-DD (or YYYY-MM, or YYYY).")

    out = {'precision': precision, 'year': None, 'month': None, 'day': None, 'season': None,
           'start': None, 'end': None}

    def need(what):
        raise PetInputError('err_need', f"For this birth-date precision, please add the {what}.", what=what)

    if precision == 'exact':
        if birth_year is None:
            need('year')
        if birth_month is None:
            need('month')
        if birth_day is None:
            need('day')
        validate_pet_birth(birth_month, birth_year, birth_day, today=today)
        d = _date(birth_year, birth_month, birth_day)
        out.update(year=birth_year, month=birth_month, day=birth_day, start=d, end=d)
    elif precision == 'month':
        if birth_month is None:
            need('month')
        if birth_year is None:            # quick check: month only → Sun, no Chinese year
            if not (isinstance(birth_month, int) and 1 <= birth_month <= 12):
                raise PetInputError('err_month', "Month must be 1-12")
            y = YEARLESS_SUN_YEAR
            out.update(month=birth_month, start=_date(y, birth_month, 1), end=_month_last_day(y, birth_month))
        else:
            validate_pet_birth(birth_month, birth_year, None, today=today)
            out.update(year=birth_year, month=birth_month, start=_date(birth_year, birth_month, 1),
                       end=min(_month_last_day(birth_year, birth_month), today))
    elif precision == 'season':
        if birth_year is None:
            need('year')
        s = (season or '').strip().lower() or None
        if s and s not in SEASON_MONTHS:
            raise PetInputError('err_season', "Season must be spring, summer, autumn or winter.")
        south = latitude is not None and latitude < 0
        if not s:
            if birth_month is None:
                need('season')
            if not (isinstance(birth_month, int) and 1 <= birth_month <= 12):
                raise PetInputError('err_month', "Month must be 1-12")
            s = next(k for k, ms in SEASON_MONTHS.items() if birth_month in ms)
            if south:
                s = _SOUTH[s]
        months = SEASON_MONTHS[_SOUTH[s] if south else s]
        validate_pet_birth(1, birth_year, None, today=today)
        if months[0] == 12:               # Dec–Feb: anchored on the month given, else Dec of the year before
            y0 = birth_year if birth_month == 12 else birth_year - 1
            start, end = _date(y0, 12, 1), _month_last_day(y0 + 1, 2)
        else:
            start, end = _date(birth_year, months[0], 1), _month_last_day(birth_year, months[-1])
        if start > today:
            raise PetInputError('err_future', "The birth date can't be in the future.")
        out.update(year=birth_year, season=s, start=start, end=min(end, today))
    elif precision == 'year':
        if birth_year is None:
            need('year')
        validate_pet_birth(1, birth_year, None, today=today)
        out.update(year=birth_year, start=_date(birth_year, 1, 1), end=min(_date(birth_year, 12, 31), today))
    return out


def birth_astrology(birth: Dict, tz_offset: float = 0.0) -> Dict:
    """What the birth window supports: Sun candidates (exact/month/season),
    Moon (exact day only, if it stays in one sign), Chinese year candidates
    (whenever the year is known)."""
    p = birth['precision']
    sun, moon, moon_certain = [], [], False
    if p == 'exact':
        w = pm.western(birth['year'], birth['month'], birth['day'], tz_offset)
        sun, moon, moon_certain = w['sun_signs'], w['moon_signs'], w['moon_certain']
    elif p in ('month', 'season'):
        sun = pm.sun_window(birth['start'], birth['end'], tz_offset)
    chinese = None
    if birth['year'] is not None and birth['start'] is not None:
        chinese = pm.chinese_window(birth['start'], birth['end'])
    return {'sun_signs': sun, 'sun_certain': len(sun) == 1, 'moon_signs': moon,
            'moon_certain': moon_certain, 'chinese': chinese}


def parse_adoption(adoption_date, birth: Dict = None, today=None):
    """Adoption ('gotcha') day → date, or None. Not in the future, not before the birth window."""
    from datetime import date as _date
    if not adoption_date:
        return None
    today = today or _date.today()
    y, m, d = _parse_partial_date(adoption_date)
    if m is None or d is None:
        raise PetInputError('err_date_format', "We couldn't read that date. Use YYYY-MM-DD (or YYYY-MM, or YYYY).")
    try:
        ad = _date(y, m, d)
    except ValueError:
        raise PetInputError('err_day', f"Day {d} doesn't exist in that month.", day=d)
    if ad > today:
        raise PetInputError('err_adoption_future', "The gotcha day can't be in the future.")
    if birth and birth.get('start') and birth.get('year') is not None and ad < birth['start']:
        raise PetInputError('err_adoption_before', "The gotcha day can't be before the birth date.")
    return ad


def gotcha_day_chart(adoption, pet_type: str, tz_offset: float = 0.0, lang: str = None) -> Optional[Dict]:
    """Celebration chart for the adoption day: the Sun sign that day (at local
    noon). Clearly not a birth chart and never part of the score."""
    if not adoption:
        return None
    lang = lang or current_lang()
    sun = pm._sign(pm._lon(pm._jd(adoption, 12 - tz_offset), swe.SUN))
    from natal_i18n import sign_in
    return {
        'kind': 'gotcha_day',
        'date': adoption.isoformat(),
        'anniversary': adoption.strftime('%m-%d'),
        'sun_sign': sun,
        'sun_element': pm.ELEMENT[sun],
        'counts_in_score': False,
        'title': pi.say(lang, 'gd_title'),
        'text': pi.say(lang, 'gd_text', pet_type, date=pi.date_text(lang, adoption),
                       sign=pi.sign_name(lang, sun), sign_in=sign_in(lang, sun),
                       line=pi.GOTCHA_LINE[sun].get(lang) or pi.GOTCHA_LINE[sun]['en']),
        'note': pi.say(lang, 'gd_note'),
    }


def owner_certainty(time_known: bool, moon_left_out: bool, lang: str = None) -> List[Dict]:
    lang = lang or current_lang()
    notes = []
    if not time_known:
        notes.append({'key': 'owner_no_time', 'text': pi.say(lang, 'cert_owner_no_time')})
    if moon_left_out:
        notes.append({'key': 'owner_moon_uncertain', 'text': pi.say(lang, 'cert_owner_moon')})
    return notes


def score_basis_notes(result: Dict, pet_type: str, lang: str = None) -> List[Dict]:
    """D5: say when the harmony index was pulled toward the middle because
    core data (Sun element, Chinese year) is missing."""
    lang = lang or current_lang()
    share = (result.get('explanation') or {}).get('certainty', {}).get('share', 1)
    if result.get('breed_only'):
        key = 'breed_only'
    elif share < 1:
        key = 'partial_core'
    else:
        return []
    return [{'key': key, 'text': pi.say(lang, 'cert_' + key, pet_type)}]


def certainty_notes(birth: Dict, astro: Dict, pet_type: str, lang: str = None,
                    has_adoption: bool = False) -> List[Dict]:
    """What is not known and how the reading handles it: [{'key', 'text'}]."""
    lang = lang or current_lang()
    notes = []
    p = birth['precision']

    def add(key, **kw):
        notes.append({'key': key, 'text': pi.say(lang, 'cert_' + key, pet_type, **kw)})

    if p == 'month':
        add('month')
    elif p == 'season':
        add('season', season=pi.season_name(lang, birth['season']), year=birth['year'])
    elif p == 'year':
        add('year')
    elif p == 'unknown':
        add('unknown')
        if not has_adoption:
            add('add_gotcha')
    if len(astro['sun_signs']) > 1:
        add('sun_several', signs=pi.sign_list(lang, astro['sun_signs']))
    if p == 'exact' and not astro['moon_certain']:
        add('moon_changed')
    elif p in ('month', 'season'):
        add('moon_unknown')
    cn = astro.get('chinese')
    if cn and len(cn['signs']) > 1:
        add('chinese_two', animals=pi.join_list(lang, [pi.animal_name(lang, c['animal']) for c in cn['signs']]))
    if p == 'month' and birth['year'] is None:
        add('no_year')
    add('no_time')
    return notes


def pet_compatibility_inputs(*, pet_type: str, breed: str, owner_sun: str,
                             owner_moon: Optional[str] = None,
                             owner_birth_date: Optional[str] = None,
                             pet_birth_year: Optional[int] = None,
                             pet_birth_month: Optional[int] = None,
                             pet_birth_day: Optional[int] = None,
                             pet_timezone_offset: float = 0.0,
                             pet_birth: Optional[Dict] = None,
                             pet_birth_precision: Optional[str] = None,
                             pet_birth_season: Optional[str] = None,
                             pet_birth_date: Optional[str] = None) -> Dict:
    """Keyword arguments for pm.compatibility() from whatever is known.

    The quick check and the full synastry both call this, so the same data
    always gives the same score; unknown parts are simply left out."""
    if pet_birth is None:
        pet_birth = normalize_birth(birth_date=pet_birth_date, birth_year=pet_birth_year,
                                    birth_month=pet_birth_month, birth_day=pet_birth_day,
                                    precision=pet_birth_precision, season=pet_birth_season)
    astro = birth_astrology(pet_birth, pet_timezone_offset or 0.0)
    pet_moon = astro['moon_signs'][0] if astro['moon_certain'] else None
    pet_cn = astro['chinese']['signs'] if astro['chinese'] else None
    owner_cn = None
    if owner_birth_date:
        try:
            owner_cn = pm.chinese_year(datetime.fromisoformat(str(owner_birth_date)[:10]).date())
        except ValueError:
            owner_cn = None
    table = _BREED_FACTS.get(pet_type, {})
    return {"breed": table.get(breed) or get_breeds_for_pet_type(pet_type).get(breed) or {},
            "owner_sun": owner_sun, "pet_suns": astro['sun_signs'],
            "owner_moon": owner_moon if pet_moon else None, "pet_moon": pet_moon,
            "owner_chinese": owner_cn, "pet_chinese": pet_cn}


# Bodies whose sign/position a pet's birth data can support:
#   day known   → everything but the Moon (Moon only when its sign is certain)
#   day unknown → only the slow planets, which move < 3° in a month
FAST_BODIES = ('Sun', 'Moon', 'Mercury', 'Venus', 'Mars')
SLOW_BODIES = ('Jupiter', 'Saturn', 'Uranus', 'Neptune', 'Pluto')
#   season known → Saturn to Pluto (Jupiter can move ~8° in a season)
SEASON_BODIES = ('Saturn', 'Uranus', 'Neptune', 'Pluto')
_PLANET_IDS = {'Sun': swe.SUN, 'Moon': swe.MOON, 'Mercury': swe.MERCURY, 'Venus': swe.VENUS,
               'Mars': swe.MARS, 'Jupiter': swe.JUPITER, 'Saturn': swe.SATURN,
               'Uranus': swe.URANUS, 'Neptune': swe.NEPTUNE, 'Pluto': swe.PLUTO}


def get_breeds_for_pet_type(pet_type: str) -> Dict:
    """Get breed database for a pet type."""
    if pet_type.lower() == 'cat':
        return CAT_BREEDS
    elif pet_type.lower() == 'dog':
        return DOG_BREEDS
    return {}

def _breed_table_name(pet_type: str) -> str:
    return 'CAT_BREEDS' if pet_type.lower() == 'cat' else 'DOG_BREEDS'


def _display_breed(pet_type: str, breed_name: str, data: Dict, lang: str = None) -> Dict:
    """Breed data with display text (description) in the request language.
    Traits / needs / dislikes stay English ids: the frontend maps them."""
    lang = lang or current_lang()
    if lang == 'en' or not data:
        return data
    loc = localized(get_breeds_for_pet_type(pet_type), 'pet_synastry', _breed_table_name(pet_type), lang)
    d = loc.get(breed_name)
    if not d:
        return data
    return {**data, 'description': d['description']}


def _display_month(influence: Dict, month: int, lang: str = None) -> Dict:
    """Month influence with health notes / personality text translated (traits stay ids)."""
    lang = lang or current_lang()
    if lang == 'en':
        return influence
    loc = localized(BIRTH_MONTH_INFLUENCES, 'pet_synastry', 'BIRTH_MONTH_INFLUENCES', lang).get(month)
    if not loc:
        return influence
    return {**influence,
            'health_considerations': loc['health_considerations'],
            'personality_notes': loc['personality_notes']}


def get_available_breeds(pet_type: str) -> List[Dict]:
    """Breeds of a pet type: `name` (English id), `display_name` (request
    language), `aliases` (search synonyms, all languages), description,
    energy level and temperament element."""
    breeds = get_breeds_for_pet_type(pet_type)
    lang = current_lang()
    aliases = pi.BREED_ALIASES.get(pet_type, {})
    out = []
    for name, data in breeds.items():
        d = _display_breed(pet_type, name, data, lang) if lang != 'en' else data
        out.append({
            'name': name,
            'display_name': pi.breed_name(lang, pet_type, name),
            'aliases': aliases.get(name, []),
            'description': d['description'],
            'energy_level': data['energy_level'],
            'element_affinity': data['element_affinity'],
            'temperament_element': data['element_affinity'],
        })
    return out

def get_breed_details(pet_type: str, breed_name: str) -> Optional[Dict]:
    """Get detailed info about a specific breed."""
    breeds = get_breeds_for_pet_type(pet_type)
    if breed_name in breeds:
        lang = current_lang()
        return {'name': breed_name, 'display_name': pi.breed_name(lang, pet_type, breed_name),
                'aliases': pi.BREED_ALIASES.get(pet_type, {}).get(breed_name, []),
                **_display_breed(pet_type, breed_name, breeds[breed_name]),
                'temperament_element': breeds[breed_name]['element_affinity']}
    return None

def get_birth_month_influence(month: int) -> Dict:
    """Get astrological influence for a birth month."""
    m = month if month in BIRTH_MONTH_INFLUENCES else 1
    return _display_month(BIRTH_MONTH_INFLUENCES[m], m)

# =============================================================================
# PET CHART CALCULATION
# =============================================================================

def calculate_pet_chart(
    pet_type: str,
    breed: str,
    birth_month: Optional[int] = None,
    birth_year: Optional[int] = None,
    birth_day: Optional[int] = None,
    birth_location_lat: float = 0.0,
    birth_location_lon: float = 0.0,
    timezone_offset: float = 0.0,
    birth_date: Optional[str] = None,
    birth_date_precision: Optional[str] = None,
    birth_season: Optional[str] = None,
    adoption_date: Optional[str] = None,
) -> Dict:
    """
    Calculate natal chart for any pet using Swiss Ephemeris.

    Only what the birth data supports (see pet_model / normalize_birth):
      exact day → Sun (1–2 signs), Moon if it stays in one sign, all planets
      month     → 2 possible Sun signs, slow planets (Jupiter–Pluto)
      season    → the season's Sun signs, Saturn–Pluto
      year      → Chinese year animal only
      unknown   → breed temperament only
    Birth time is never assumed, so there are no houses / Ascendant.
    """
    breeds = get_breeds_for_pet_type(pet_type)
    default_breed = pi.MIXED_BREED.get(pet_type, 'Mixed Breed')
    breed_data = breeds.get(breed, breeds.get(default_breed, list(breeds.values())[0]))
    lang = current_lang()

    birth = normalize_birth(birth_date=birth_date, birth_year=birth_year, birth_month=birth_month,
                            birth_day=birth_day or None, precision=birth_date_precision,
                            season=birth_season, latitude=birth_location_lat)
    adoption = parse_adoption(adoption_date, birth)
    tz = timezone_offset or 0.0
    astro = birth_astrology(birth, tz)
    p = birth['precision']
    sun_signs = astro['sun_signs']
    sun_sign = sun_signs[0] if sun_signs else None
    moon_sign = astro['moon_signs'][0] if astro['moon_certain'] else None
    chinese = astro['chinese'] or {'signs': [], 'certain': False}
    month = birth['month']
    month_influence = BIRTH_MONTH_INFLUENCES.get(month) if month else None

    planets = {}
    bodies = {'exact': FAST_BODIES + SLOW_BODIES, 'month': SLOW_BODIES,
              'season': SEASON_BODIES}.get(p, ())
    if bodies:
        mid = birth['start'] + (birth['end'] - birth['start']) / 2
        jd = swe.julday(mid.year, mid.month, mid.day, 12.0 - tz)
        # The whole birth window (first day 00:00 to last day 24:00, local):
        # the birth time is never known, so an aspect is only listed when it
        # holds at both ends of the window (see _compute_inter_aspects).
        s_, e_ = birth['start'], birth['end']
        jd_lo = swe.julday(s_.year, s_.month, s_.day, 0.0 - tz)
        jd_hi = swe.julday(e_.year, e_.month, e_.day, 24.0 - tz)
        for planet_name in bodies:
            if planet_name == 'Moon' and not astro['moon_certain']:
                continue
            try:
                result, _ = swe.calc_ut(jd, _PLANET_IDS[planet_name], swe.FLG_MOSEPH | swe.FLG_SPEED)
                lo, _ = swe.calc_ut(jd_lo, _PLANET_IDS[planet_name], swe.FLG_MOSEPH)
                hi, _ = swe.calc_ut(jd_hi, _PLANET_IDS[planet_name], swe.FLG_MOSEPH)
            except Exception:
                continue
            sign, degree_in_sign = get_sign_from_longitude(result[0])
            planets[planet_name] = {'sign': sign, 'degree': int(degree_in_sign), 'longitude': result[0],
                                    'longitude_window': [round(lo[0], 4), round(hi[0], 4)],
                                    'speed': result[3], 'retrograde': result[3] < 0}
        if 'Moon' in planets:
            planets['Moon']['sign'] = moon_sign
        if 'Sun' in planets:
            # The Sun's sign is the ephemeris answer for the whole local day.
            planets['Sun']['sign'] = sun_sign
            planets['Sun']['certain'] = astro['sun_certain']

    # Element balance from the supported planets; the Sun counts through its
    # possible sign(s), exactly like the score does.
    element_balance = {'Fire': 0, 'Earth': 0, 'Air': 0, 'Water': 0}
    for p_name, p_data in planets.items():
        if p_name != 'Sun':
            element_balance[get_element_for_sign(p_data['sign'])] += PLANET_WEIGHTS.get(p_name, 3)
    for s_sign in sun_signs:
        element_balance[get_element_for_sign(s_sign)] += PLANET_WEIGHTS['Sun'] / len(sun_signs)
    temperament_element = breed_data.get('element_affinity', 'Earth')
    element_balance[temperament_element] += 8
    dominant_element = max(element_balance, key=element_balance.get)

    # Energy: one source everywhere — the breed's 1–5 rating (a fact).
    energy = breed_data['energy_level']

    # Stable order: breed traits first, then month traits, no duplicates.
    combined_traits = list(dict.fromkeys(breed_data['traits'] + (month_influence['traits'] if month_influence else [])))

    compatible, _ = pm.derived_signs(breed_data)
    growth = pm.growth_signs(breed_data, exclude=sun_signs)

    breed_key = breed if breed in breeds else default_breed
    if lang != 'en':
        breed_data = _display_breed(pet_type, breed_key, breed_data, lang)
    if month_influence:
        month_influence = _display_month(month_influence, month, lang)

    return {
        'pet_type': pet_type,
        'breed': breed,
        'breed_display_name': pi.breed_name(lang, pet_type, breed_key),
        'breed_data': breed_data,
        'birth_month': month,
        'birth_year': birth['year'],
        'birth_day': birth['day'],
        'birth_date_precision': p,
        'birth_season': birth['season'],
        'birth_window': ({'start': birth['start'].isoformat(), 'end': birth['end'].isoformat()}
                         if birth['start'] else None),
        'birth': birth,
        'birth_location_lat': birth_location_lat,
        'birth_location_lon': birth_location_lon,
        'timezone_offset': tz,
        'sun_sign': sun_sign,
        'sun_signs': sun_signs,
        'sun_certain': astro['sun_certain'],
        'sun_elements': list(dict.fromkeys(pm.ELEMENT[s] for s in sun_signs)),
        'moon_sign': moon_sign,
        'moon_certain': astro['moon_certain'],
        'chinese_zodiac': chinese,
        # The breed's temperament element — never the Sun element.
        'temperament_element': temperament_element,
        'breed_element': temperament_element,
        'temperament_text': pi.say(lang, 'temperament', pet_type, element=temperament_element),
        'archetype': pi.archetype(lang, temperament_element,
                                  pm.ELEMENT[sun_signs[0]] if len(sun_signs) == 1 else None),
        'planets': planets,
        'element_balance': element_balance,
        'dominant_element': dominant_element,
        'month_influence': month_influence,
        'energy_level': energy,
        'energy_source': 'breed',
        'adjusted_energy': energy,
        'combined_traits': combined_traits,
        'ruling_planet': breed_data['ruling_planet'],
        'compatible_signs': compatible,
        'growth_signs': growth,
        'challenging_signs': growth,
        'needs': breed_data['needs'],
        'dislikes': breed_data['dislikes'],
        'certainty': certainty_notes(birth, astro, pet_type, lang, has_adoption=adoption is not None),
        'gotcha_day': gotcha_day_chart(adoption, pet_type, tz, lang),
    }

# =============================================================================
# SYNASTRY CALCULATION
# =============================================================================

def _compute_inter_aspects(owner_planets: Dict, pet_planets: Dict, pet_type: str = 'cat') -> List[Dict]:
    """Compute inter-chart aspects between owner and pet planets with detailed interpretations.

    `pet_planets` must already be limited to what the pet's birth data
    supports (calculate_pet_chart does this). The aspects describe the bond;
    they are not part of the harmony index (`scored: False`)."""
    # Same orbs as the human synastry (F6): majors 6°, 7° with the Sun or
    # Moon, the sextile 4° / 5° (astro_calculator.synastry_orb_limit), and
    # no outer–outer contacts: owner and pet Uranus / Neptune / Pluto aspects
    # are shared by everyone born in those years, not a trait of this bond.
    from astro_calculator import GENERATIONAL, SYNASTRY_MAJORS, synastry_orb_limit
    targets = {name: SYNASTRY_MAJORS[name]
               for name in ('Conjunction', 'Sextile', 'Square', 'Trine', 'Opposition')}
    aspects = []
    pet_label = "dog" if pet_type == "dog" else "cat"
    # The ten planets only (no nodes, no angles); an owner Moon whose sign is
    # uncertain (birth time unknown, Moon near a sign edge) is left out.
    owner_planets = {k: v for k, v in owner_planets.items()
                     if k in PLANET_WEIGHTS and not (k == 'Moon' and v.get('uncertain'))}

    def _sep(a: float, b: float) -> float:
        d = abs(a - b) % 360
        return 360 - d if d > 180 else d

    for o_name, o_data in owner_planets.items():
        for p_name, p_data in pet_planets.items():
            if o_name in GENERATIONAL and p_name in GENERATIONAL:
                continue
            o_lon = o_data.get('longitude', 0)
            p_lon = p_data.get('longitude', 0)
            angle = _sep(o_lon, p_lon)
            # The pet's birth time (and for month/season dates the day) is
            # unknown: the aspect must hold over the whole birth window, so
            # a fast Moon (≈13° a day) or a month of Jupiter is never listed
            # as certain from one guessed moment.
            window = [_sep(o_lon, x) for x in (p_data.get('longitude_window') or [])]
            for asp_name, target in targets.items():
                orb = synastry_orb_limit(o_name, p_name, asp_name)
                if abs(angle - target) <= orb:
                    if any(abs(w - target) > orb for w in window):
                        break
                    actual_orb = round(abs(angle - target), 2)
                    o_weight = PLANET_WEIGHTS.get(o_name, 3)
                    p_weight = PLANET_WEIGHTS.get(p_name, 3)
                    base_harmony = ASPECT_HARMONY.get(asp_name, 0)
                    orb_factor = 1.0 - (actual_orb / max(orb, 1))
                    weighted_score = base_harmony * ((o_weight + p_weight) / 20) * orb_factor
                    
                    # Generate detailed interpretation
                    interpretation = _generate_aspect_interpretation(
                        o_name, p_name, asp_name, pet_label, weighted_score
                    )
                    kind = aspect_kind(asp_name)
                    nature = aspect_nature(asp_name)

                    aspects.append({
                        'owner_planet': o_name,
                        'pet_planet': p_name,
                        'aspect': asp_name,
                        'orb': actual_orb,
                        'harmony_score': round(weighted_score, 2),
                        'owner_weight': o_weight,
                        'pet_weight': p_weight,
                        'meaning': interpretation['meaning'],
                        'pet_behavior': interpretation['pet_behavior'],
                        'owner_experience': interpretation['owner_experience'],
                        'advice': interpretation['advice'],
                        'kind': kind,
                        # Real nature of the contact (aspects are not scored):
                        # blend (conjunction) · flow (trine, sextile) ·
                        # growth (square, opposition). `kind` stays for
                        # installed builds (flow | growth).
                        'nature': nature,
                        'nature_label': pi.say(current_lang(), 'nature_' + nature),
                        'strength': round((o_weight + p_weight) / 20 * orb_factor, 3),
                        'scored': False,
                        'certain': True,
                    })
                    break

    # Strongest contacts first by planet weight and tightness only, not by a
    # harmony sign, so the list isn't tilted towards trines (aspects are not
    # part of the score); ties in a fixed order.
    aspects.sort(key=lambda x: (-x['strength'], x['orb'], x['owner_planet'], x['pet_planet']))
    return aspects


FLOW_ASPECTS = ('Conjunction', 'Trine', 'Sextile')


def aspect_kind(aspect: str) -> str:
    """'flow' (conjunction, trine, sextile) or 'growth' (square, opposition):
    the wording follows the aspect TYPE, never the orb-weighted number, so a
    wide sextile is never described as friction."""
    return 'flow' if aspect in FLOW_ASPECTS else 'growth'


def aspect_nature(aspect: str) -> str:
    """'blend' (conjunction), 'flow' (trine, sextile) or 'growth' (square,
    opposition): the label the app shows for a pet contact."""
    if aspect == 'Conjunction':
        return 'blend'
    return aspect_kind(aspect)


def _generate_aspect_interpretation(owner_planet: str, pet_planet: str, aspect: str, pet_label: str, harmony: float) -> Dict:
    """Generate detailed interpretation for a planetary aspect."""
    lang = current_lang()
    if lang != 'en':
        return pi.aspect_interpretation(lang, owner_planet, pet_planet, aspect, pet_label, harmony)

    # Planet meanings
    planet_meanings = {
        'Sun': {'owner': 'core identity and vitality', 'pet': 'basic temperament'},
        'Moon': {'owner': 'emotions and nurturing style', 'pet': 'emotional needs and comfort'},
        'Mercury': {'owner': 'communication style', 'pet': 'learning and responsiveness'},
        'Venus': {'owner': 'affection and values', 'pet': 'social nature and pleasure'},
        'Mars': {'owner': 'energy and assertiveness', 'pet': 'activity level and drive'},
        'Jupiter': {'owner': 'optimism and generosity', 'pet': 'playfulness and expansion'},
        'Saturn': {'owner': 'discipline and responsibility', 'pet': 'boundaries and routine'},
        'Uranus': {'owner': 'uniqueness and change', 'pet': 'unpredictability'},
        'Neptune': {'owner': 'intuition and spirituality', 'pet': 'sensitivity and dreams'},
        'Pluto': {'owner': 'transformation and intensity', 'pet': 'deep instincts'}
    }
    
    # Aspect interpretations
    # 'link' and 'desc' are complete noun phrases (with their article) so the
    # sentence below reads correctly for every aspect.
    aspect_types = {
        'Conjunction': {'link': 'a merging connection', 'desc': 'a powerful fusion of energies'},
        'Trine': {'link': 'a flowing connection', 'desc': 'natural harmony and ease'},
        'Sextile': {'link': 'a connection full of opportunity', 'desc': 'a supportive link with room to grow'},
        'Square': {'link': 'a stretching connection', 'desc': 'friction that sparks growth'},
        'Opposition': {'link': 'a balancing connection', 'desc': 'an interplay of complementary energies'},
    }
    
    o_meaning = planet_meanings.get(owner_planet, {'owner': 'energy', 'pet': 'nature'})
    p_meaning = planet_meanings.get(pet_planet, {'owner': 'energy', 'pet': 'nature'})
    asp_info = aspect_types.get(aspect, {'link': 'a connection', 'desc': 'linked energies'})
    
    is_harmonious = aspect_kind(aspect) == 'flow'
    
    # Generate meaning
    # "core identity and vitality" is plural: "form"; "communication style": "forms".
    verb = "form" if " and " in o_meaning['owner'] else "forms"
    meaning = f"Your {o_meaning['owner']} {verb} {asp_info['link']} with your {pet_label}'s {p_meaning['pet']}. This creates {asp_info['desc']}."
    
    # Generate pet behavior descriptions
    pet_behaviors = {
        'Sun': {
            'harmonious': f"Your {pet_label} naturally gravitates toward you, recognizing you as their person.",
            'growth': f"Your {pet_label} may sometimes assert independence, testing boundaries."
        },
        'Moon': {
            'harmonious': f"Your {pet_label} feels emotionally secure with you and shows it through contentment.",
            'growth': f"Your {pet_label} may have varying moods that don't always sync with yours."
        },
        'Mercury': {
            'harmonious': f"Your {pet_label} responds well to your voice and picks up on your cues quickly.",
            'growth': f"Communication may require patience - try different approaches."
        },
        'Venus': {
            'harmonious': f"Your {pet_label} shows obvious affection and enjoys being pampered by you.",
            'growth': f"Your {pet_label} may have different comfort preferences than you expect."
        },
        'Mars': {
            'harmonious': f"Your {pet_label}'s drive and your own energy fall into step easily.",
            'growth': f"Activity level differences may require conscious balancing."
        },
        'Jupiter': {
            'harmonious': f"Your {pet_label} brings joy and expansiveness to your life.",
            'growth': f"Your {pet_label} may push boundaries in their enthusiasm."
        },
        'Saturn': {
            'harmonious': f"Your {pet_label} respects routines and appreciates structure you provide.",
            'growth': f"Your {pet_label} may resist some rules or feel restricted."
        }
    }
    
    pet_behavior = pet_behaviors.get(pet_planet, {}).get(
        'harmonious' if is_harmonious else 'growth',
        f"Your {pet_label} expresses their {p_meaning['pet']} in ways that {'complement' if is_harmonious else 'contrast with'} your energy."
    )
    
    # Generate owner experience
    owner_experiences = {
        'Sun': {
            'harmonious': "You feel naturally connected and recognize aspects of yourself in your pet.",
            'growth': "You may need to consciously adapt your expectations."
        },
        'Moon': {
            'harmonious': "Your emotional bond feels deep and nurturing.",
            'growth': "Your nurturing style may need adjustment for this pet."
        },
        'Mercury': {
            'harmonious': "You understand each other's signals intuitively.",
            'growth': "You're learning a new 'language' together."
        },
        'Venus': {
            'harmonious': "The affection flows naturally between you.",
            'growth': "Learning each other's love languages takes time."
        },
        'Mars': {
            'harmonious': "Your energy and activity preferences align well.",
            'growth': "Managing energy differences is part of your journey."
        }
    }
    
    owner_experience = owner_experiences.get(owner_planet, {}).get(
        'harmonious' if is_harmonious else 'growth',
        f"You {'naturally resonate with' if is_harmonious else 'are learning to understand'} this aspect of your pet's nature."
    )
    
    # Generate advice
    advice_harmonious = [
        f"Nurture this natural connection through quality time together.",
        f"This aspect is a gift - let it flow naturally.",
        f"Build on this strength with regular bonding activities.",
        f"Trust the natural harmony you share in this area."
    ]
    
    advice_growth = [
        "Patience and consistency will help bridge this difference.",
        "See this as an opportunity for mutual growth.",
        "Small adjustments from both sides will ease this tension.",
        "Working through this together will deepen your bond."
    ]

    pool = advice_harmonious if is_harmonious else advice_growth
    advice = pool[pm.stable_index(len(pool), owner_planet, pet_planet, aspect)]
    
    return {
        'meaning': meaning,
        'pet_behavior': pet_behavior,
        'owner_experience': owner_experience,
        'advice': advice
    }

def sun_element_text(owner_el: str, pet_suns: List[str], pet_type: str, lang: str = None) -> str:
    """The Sun-element sentence. A shared/same element is only ever claimed
    when the pet's Sun sign is certain (one sign)."""
    lang = lang or current_lang()
    if not pet_suns:
        return pi.say(lang, 'sun_el_unknown', pet_type)
    if len(pet_suns) > 1:
        return pi.say(lang, 'sun_el_several', pet_type, signs=pi.sign_list(lang, pet_suns),
                      elements=pi.element_list(lang, [pm.ELEMENT[x] for x in pet_suns]))
    return pi.say(lang, f'sun_pair_{owner_el}|{pm.ELEMENT[pet_suns[0]]}', pet_type)


def _element_compat_desc(owner_el: str, pet_el: str) -> str:
    """Kept for older callers: the Sun-element sentence for one certain pet element."""
    sign = next(s for s in SIGNS if pm.ELEMENT[s] == pet_el)
    return sun_element_text(owner_el, [sign], 'cat')


def sign_relation(owner_sun: str, breed_data: Dict, pet_suns: List[str]) -> str:
    """'natural' | 'growth' | 'balanced' — the owner's Sun sign against the breed's
    derived lists (the 'growth' list never contains the pet's own Sun signs)."""
    if owner_sun in pm.derived_signs(breed_data)[0]:
        return 'natural'
    if owner_sun in pm.growth_signs(breed_data, exclude=pet_suns):
        return 'growth'
    return 'balanced'


def calculate_pet_owner_synastry(owner_chart: Dict, pet_chart: Dict) -> Dict:
    """
    Calculate synastry between owner and pet using planetary aspects,
    breed characteristics, and weighted scoring.
    """
    breed_data = pet_chart['breed_data']
    pet_type = pet_chart.get('pet_type', 'cat')
    breed_name = pet_chart.get('breed', 'Unknown')
    owner_planets = owner_chart.get('planets', {})
    pet_planets = pet_chart.get('planets', {})
    lang = current_lang()

    # Inter-chart aspects (pet planets are already limited to what the birth
    # data supports).
    raw_aspects = _compute_inter_aspects(owner_planets, pet_planets, pet_type)
    precision = pet_chart.get('birth_date_precision') or ('exact' if pet_chart.get('birth_day') else 'month')

    owner_sun = owner_chart.get('sun_sign')
    if not owner_sun:
        raise ValueError("owner chart has no sun_sign")
    pet_suns = pet_chart.get('sun_signs') or []
    sun_certain = len(pet_suns) == 1
    owner_element = get_element_for_sign(owner_sun)
    pet_elements = [get_element_for_sign(x) for x in pet_suns]
    # Owner Moon only when its sign is certain (birth time may be unknown).
    o_moon = (owner_chart.get('planets') or {}).get('Moon') or {}
    owner_moon = None if (owner_chart.get('moon_uncertain') or o_moon.get('uncertain')) \
        else (owner_chart.get('moon_sign') or o_moon.get('sign'))
    owner_time_known = owner_chart.get('time_known', True) is not False
    temperament_el = pet_chart.get('temperament_element') or breed_data.get('element_affinity')

    birth = pet_chart.get('birth') or normalize_birth(
        birth_year=pet_chart.get('birth_year'), birth_month=pet_chart.get('birth_month'),
        birth_day=pet_chart.get('birth_day'))
    inputs = pet_compatibility_inputs(
        pet_type=pet_type, breed=breed_name, owner_sun=owner_sun,
        owner_moon=owner_moon,
        owner_birth_date=owner_chart.get('birth_date'),
        pet_birth=birth, pet_timezone_offset=pet_chart.get('timezone_offset') or 0.0)
    owner_cn = inputs['owner_chinese']
    result = pm.compatibility(**inputs)
    final_score = result['score']        # harmony index 60–100 (scoring.py)
    sun_part = result['components'].get('sun_element')
    element_compat = round(sun_part['score'] / 100, 2) if sun_part else None

    relation = sign_relation(owner_sun, breed_data, pet_suns)
    recommendations = _generate_pet_recommendations(pet_type, breed_data, owner_element, raw_aspects,
                                                    aspects_scored=ASPECTS_SCORED)
    dynamics = _generate_dynamics(owner_element, pet_elements[0] if sun_certain else None,
                                  breed_data, pet_type, raw_aspects, temperament_el)
    breed_compatibility = _generate_breed_compatibility_factors(breed_data, owner_element, pet_type)

    aspects_notes = [tx(lang, 'asp_unscored', "Aspects describe the texture of your bond; the harmony index is built from the elements, the Chinese zodiac and breed temperament.")]
    if precision == 'month':
        aspects_notes.insert(0, tx(lang, 'asp_day_unknown', "Birth day unknown: only the slow planets (Jupiter to Pluto), which barely move in a month, are compared."))
    elif precision == 'season':
        aspects_notes.insert(0, tx(lang, 'asp_season', "Only the birth season is known: only Saturn to Pluto, which barely move in a season, are compared."))
    elif precision in ('year', 'unknown'):
        aspects_notes.insert(0, tx(lang, 'asp_none', "Without a birth month there are no planet positions to compare, so there are no aspects."))
    if precision in ('exact', 'month', 'season'):
        aspects_notes.insert(len(aspects_notes) - 1, tx(lang, 'asp_window', "The birth time isn't known, so a contact is listed only if it holds across the whole possible birth window."))

    return {
        'compatibility_score': final_score,
        'raw_score': result['raw_score'],
        'band': result['band'],
        'score_scale': result['score_scale'],
        'model_version': result['model_version'],
        'synastry_aspects': raw_aspects[:10],  # Top 10 aspects
        'aspects_scored': ASPECTS_SCORED,
        'aspects_basis': {'exact': 'birth_day', 'month': 'slow_planets_only',
                          'season': 'outer_planets_only'}.get(precision, 'none'),
        'aspects_notes': aspects_notes,
        'element_compatibility': {
            # Sun elements only. The breed's temperament element is separate.
            'owner_element': owner_element,
            'pet_element': pet_elements[0] if sun_certain else None,
            'pet_elements': pet_elements,
            'pet_sun_certain': sun_certain,
            'compatibility': element_compat,
            'description': sun_element_text(owner_element, pet_suns, pet_type, lang),
            'temperament_element': temperament_el,
            'temperament_text': pi.say(lang, 'temperament', pet_type, element=temperament_el),
            'archetype': pi.archetype(lang, temperament_el, pet_elements[0] if sun_certain else None),
        },
        'sign_compatibility': {
            'owner_sun': owner_sun,
            'pet_sun': pet_suns[0] if sun_certain else None,
            'pet_suns': pet_suns,
            'relation': relation,
            'is_compatible_sign': relation == 'natural',
            'is_growth_sign': relation == 'growth',
            'is_challenging_sign': relation == 'growth',
            'description': pi.say(lang, 'rel_' + relation, sign=pi.sign_name(lang, owner_sun)),
        },
        'breed_compatibility': breed_compatibility,
        'dynamics': dynamics,
        'recommendations': recommendations,
        'summary': _generate_summary(final_score, pet_type),
        'level': result['level'],
        'score_breakdown': result['components'],
        'score_breakdown_text': breakdown_texts(result['components'], breed_data, lang),
        'explanation': result['explanation'],
        # Only the breed is known (no birth data): the app shows a chip; the
        # index is capped at 85 (pet_model.BREED_ONLY_RAW_CAP).
        'breed_only': bool(result.get('breed_only')),
        'certainty': (pet_chart.get('certainty') or []) + score_basis_notes(result, pet_type, lang)
                     + owner_certainty(owner_time_known, owner_moon is None, lang),
        'owner_chinese_zodiac': owner_cn,
        'pet_chinese_zodiac': pet_chart.get('chinese_zodiac'),
        'gotcha_day': pet_chart.get('gotcha_day'),
    }


# The harmony index (scoring.py) is built from elements, Chinese zodiac and
# breed temperament; aspects describe texture only.
ASPECTS_SCORED = False

# One source for breed-energy wording (R2-20): every energy statement
# (dynamics, factors, recommendations, quick-compatibility tips) reads the
# tier, so a 4/5 breed is never "balanced" in one card and "high-energy" in
# the next. 1–2 calm · 3 balanced · 4–5 active.
ENERGY_ACTIVE = 4


def energy_tier(energy) -> str:
    e = int(energy or 3)
    return 'active' if e >= ENERGY_ACTIVE else 'calm' if e <= 2 else 'balanced'


def breakdown_texts(components: Dict, breed_data: Dict, lang: str = None) -> Dict:
    """Display sentences for score_breakdown parts (score_breakdown itself
    stays language-independent). The breed ("lifestyle") part speaks from the
    breed's energy rating only, never from the owner's Sun sign: use this in
    place of "suits your lifestyle ({el} Sun)"."""
    lang = lang or current_lang()
    out = {}
    if 'lifestyle' in components:
        out['lifestyle'] = pi.say(lang, 'life_' + energy_tier(breed_data.get('energy_level', 3)))
    return out


def _generate_dynamics(owner_element: str, pet_element: Optional[str], breed_data: Dict, pet_type: str,
                       aspects: List[Dict], temperament_element: Optional[str] = None) -> Dict:
    """Relationship dynamics. `pet_element` is the pet's Sun element only when
    the Sun sign is certain; otherwise the bond type uses the temperament
    element and says so (`primary_bond_basis`)."""

    lang = current_lang()
    energy = breed_data.get('energy_level', 3)
    independence = breed_data.get('independence', 3)
    affection = breed_data.get('affection', 3)
    intelligence = breed_data.get('intelligence', 3)
    
    pet_label = "dog" if pet_type == "dog" else "cat"
    
    # Primary bond type based on elements
    bond_types = {
        ('Fire', 'Fire'): 'Passionate Partners',
        ('Fire', 'Air'): 'Dynamic Duo',
        ('Fire', 'Earth'): 'Grounding Force',
        ('Fire', 'Water'): 'Steam & Passion',
        ('Earth', 'Earth'): 'Stable Companions',
        ('Earth', 'Water'): 'Nurturing Bond',
        ('Earth', 'Air'): 'Balanced Partnership',
        ('Air', 'Air'): 'Intellectual Connection',
        ('Air', 'Water'): 'Intuitive Understanding',
        ('Water', 'Water'): 'Deep Emotional Bond',
    }
    basis = 'sun' if pet_element else 'temperament'
    el_key = tuple(sorted([owner_element, pet_element or temperament_element or owner_element]))
    primary_bond = bond_types.get(el_key, 'Unique Connection')
    
    # Communication style
    if affection >= 4 and independence <= 2:
        comm_style = tx(lang, 'comm_1', f"Your {pet_label} communicates through constant physical affection and seeks your attention actively. They'll let you know exactly what they need.", pet_type=pet_type)
    elif independence >= 4:
        comm_style = tx(lang, 'comm_2', f"Your {pet_label} has a subtle communication style - watch for quiet cues and body language rather than overt demands for attention.", pet_type=pet_type)
    elif intelligence >= 4:
        comm_style = tx(lang, 'comm_3', f"This clever {pet_label} quickly learns to communicate their needs effectively. They may develop unique signals just for you.", pet_type=pet_type)
    else:
        comm_style = tx(lang, 'comm_4', f"Your {pet_label} communicates in a balanced way - sometimes vocal, sometimes through body language. Pay attention to both.", pet_type=pet_type)
    
    # Activity harmony
    if energy_tier(energy) == 'active':
        if owner_element in ['Fire', 'Air']:
            activity = tx(lang, 'act_1', f"This lively {pet_label} comes alive with activity: plenty of play and small adventures, at a pace you choose.", pet_type=pet_type)
        else:
            activity = tx(lang, 'act_2', f"This energetic {pet_label} will invite you to move more; a regular daily slot for play suits them.", pet_type=pet_type)
    elif energy_tier(energy) == 'calm':
        if owner_element in ['Earth', 'Water']:
            activity = tx(lang, 'act_3', f"A calm {pet_label}: quiet moments and peaceful companionship come easily here.", pet_type=pet_type)
        else:
            activity = tx(lang, 'act_4', f"This calm {pet_label} provides a soothing presence. They're ideal for quiet evenings at home.", pet_type=pet_type)
    else:
        activity = tx(lang, 'act_5', f"A balanced activity level - your {pet_label} enjoys both playtime and relaxation, adapting to your energy.", pet_type=pet_type)
    
    # Emotional connection
    if affection >= 4:
        emotional = tx(lang, 'emo_1', f"Deep emotional bond likely - this {pet_label} forms strong attachments and will become your devoted companion.", pet_type=pet_type)
    elif independence >= 4 and affection >= 3:
        emotional = tx(lang, 'emo_2', f"Independent but loving - your {pet_label} shows affection on their own terms, making each moment special.", pet_type=pet_type)
    elif independence >= 4:
        emotional = tx(lang, 'emo_3', f"Respectful connection - your {pet_label} appreciates a relationship that honors their need for space.", pet_type=pet_type)
    else:
        emotional = tx(lang, 'emo_4', f"Warm, steady bond - expect consistent affection and companionship from your {pet_label}.", pet_type=pet_type)
    
    # Natural strengths
    strengths = []
    if affection >= 4:
        strengths.append(tx(lang, 'str_1', f"Your {pet_label}'s natural affection creates a warm, loving atmosphere", pet_type=pet_type))
    if intelligence >= 4:
        strengths.append(tx(lang, 'str_2', f"High intelligence makes training and communication easier", pet_type=pet_type))
    if energy_tier(energy) == 'balanced':
        strengths.append(tx(lang, 'str_3', "Balanced energy level suits various lifestyles", pet_type=pet_type))
    if breed_data.get('social_with_strangers', 3) >= 4:
        strengths.append(tx(lang, 'str_4', f"Friendly nature makes your {pet_label} great with visitors", pet_type=pet_type))
    if pet_element and owner_element == pet_element:     # only with a certain pet Sun sign
        strengths.append(tx(lang, 'str_5', f"Shared {owner_element} element creates natural understanding", pet_type=pet_type, element=owner_element))
    
    # Growth areas
    growth = []
    if independence >= 4 and owner_element in ['Fire', 'Water']:
        growth.append(tx(lang, 'gro_1', "Giving them time alone, and seeing what they do with it", pet_type=pet_type))
    if energy_tier(energy) == 'active' and owner_element in ['Earth', 'Water']:
        growth.append(tx(lang, 'gro_2', "Finding a daily slot for their high energy: a bit more movement, for both of you", pet_type=pet_type))
    if breed_data.get('grooming_needs', 2) >= 4:
        growth.append(tx(lang, 'gro_3', "A regular brushing ritual that you both look forward to", pet_type=pet_type))
    if breed_data.get('vocalization', 3) >= 4:
        growth.append(tx(lang, 'gro_4', "Learning their many sounds: there is a lot being said", pet_type=pet_type))
    
    return {
        'primary_bond_type': primary_bond,
        'primary_bond_basis': basis,
        'communication_style': comm_style,
        'activity_harmony': activity,
        'emotional_connection': emotional,
        'natural_strengths': strengths,
        'growth_areas': growth
    }


def _generate_breed_compatibility_factors(breed_data: Dict, owner_element: str, pet_type: str) -> Dict:
    """Generate breed-specific compatibility factors."""
    lang = current_lang()
    factors = []
    pet_label = "dog" if pet_type == "dog" else "cat"
    
    energy = breed_data.get('energy_level', 3)
    independence = breed_data.get('independence', 3)
    affection = breed_data.get('affection', 3)
    grooming = breed_data.get('grooming_needs', 2)
    intelligence = breed_data.get('intelligence', 3)
    vocalization = breed_data.get('vocalization', 3)
    social = breed_data.get('social_with_strangers', 3)
    
    # Energy level factor
    if energy_tier(energy) == 'active':
        if owner_element in ['Fire', 'Air']:
            factors.append({
                'factor': 'Energy Match',
                'status': 'excellent',
                'description': tx(lang, 'fac_energy_match', f"This {pet_label} likes to move: shared play and small outings give your days together an easy pace.", pet_type=pet_type, element=owner_element)
            })
        else:
            factors.append({
                'factor': 'Energy Level',
                'status': 'attention_needed',
                'description': tx(lang, 'fac_energy_level', f"This {pet_label} needs lots of exercise - plan for active daily routines.", pet_type=pet_type)
            })
    elif energy_tier(energy) == 'calm':
        if owner_element in ['Earth', 'Water']:
            factors.append({
                'factor': 'Calm Compatibility',
                'status': 'excellent',
                'description': tx(lang, 'fac_calm', f"This relaxed {pet_label} is happy with a quiet home rhythm.", pet_type=pet_type)
            })
        else:
            factors.append({
                'factor': 'Activity Mismatch',
                'status': 'note',
                'description': tx(lang, 'fac_mismatch', f"This mellow {pet_label} may not keep up with high-energy activities.", pet_type=pet_type)
            })
    
    # Independence factor
    if independence >= 4:
        factors.append({
            'factor': 'Independence',
            'status': 'good' if owner_element in ['Air', 'Fire'] else 'note',
            'description': tx(lang, 'fac_indep', f"This {pet_label} values alone time - perfect if you have a busy schedule.", pet_type=pet_type)
        })
    elif independence <= 2:
        factors.append({
            'factor': 'Companionship Need',
            'status': 'attention_needed' if owner_element in ['Air', 'Fire'] else 'good',
            'description': tx(lang, 'fac_companion', f"This {pet_label} thrives on company and may struggle with long absences.", pet_type=pet_type)
        })
    
    # Affection factor
    if affection >= 4:
        factors.append({
            'factor': 'Affection Level',
            'status': 'excellent',
            'description': tx(lang, 'fac_affection', f"Expect lots of love! This {pet_label} is naturally affectionate and devoted.", pet_type=pet_type)
        })
    
    # Grooming factor
    if grooming >= 4:
        factors.append({
            'factor': 'Grooming Needs',
            'status': 'attention_needed',
            'description': tx(lang, 'fac_grooming', f"High maintenance coat requires daily grooming commitment.", pet_type=pet_type)
        })
    elif grooming <= 2:
        factors.append({
            'factor': 'Low Maintenance',
            'status': 'good',
            'description': tx(lang, 'fac_lowmaint', f"Easy-care coat needs minimal grooming - more time for bonding!", pet_type=pet_type)
        })
    
    # Intelligence factor
    if intelligence >= 4:
        factors.append({
            'factor': 'Intelligence',
            'status': 'excellent',
            'description': tx(lang, 'fac_intel', f"Highly intelligent - responds well to training and mental stimulation.", pet_type=pet_type)
        })
    
    # Social factor
    if social >= 4:
        factors.append({
            'factor': 'Sociability',
            'status': 'good',
            'description': tx(lang, 'fac_social', f"Friendly with visitors - great for social households.", pet_type=pet_type)
        })
    elif social <= 2:
        factors.append({
            'factor': 'Reserved Nature',
            'status': 'note',
            'description': tx(lang, 'fac_reserved', f"May be wary of strangers - ideal for quieter homes.", pet_type=pet_type)
        })
    
    return {
        'factors': factors[:6]  # Return top 6 factors
    }

def _generate_pet_recommendations(pet_type: str, breed_data: Dict, owner_element: str, aspects: List[Dict],
                                  aspects_scored: bool = False) -> Dict:
    """Generate recommendations based on pet type, breed, and synastry.
    Aspect-count lines ("strong planetary harmony", "a few aspects are growth
    points") only when aspects are part of the score; the pet harmony index
    never scores aspects (aspects_scored: False), so they are left out."""
    lang = current_lang()
    energy = breed_data.get('energy_level', 3)
    independence = breed_data.get('independence', 3)
    affection = breed_data.get('affection', 3)
    grooming = breed_data.get('grooming_needs', 2)
    trainability = breed_data.get('trainability', 3) if pet_type == 'dog' else None
    intelligence = breed_data.get('intelligence', 3)
    vocalization = breed_data.get('vocalization', 3)

    pet_label = "dog" if pet_type == "dog" else "cat"
    
    strengths = []
    challenges = []
    activities = []
    comm_tips = []
    care_routines = []
    daily_rituals = []

    # Strengths based on positive aspects
    harmonious_aspects = [a for a in aspects if aspect_kind(a.get('aspect')) == 'flow']
    if aspects_scored and len(harmonious_aspects) >= 3:
        strengths.append(tx(lang, 'rs_1', f"Strong planetary harmony creates natural understanding between you", pet_type=pet_type))
    if affection >= 4:
        strengths.append(tx(lang, 'rs_2', f"Your {pet_label}'s affectionate nature strengthens your emotional bond", pet_type=pet_type))
    if intelligence >= 4:
        strengths.append(tx(lang, 'rs_3', f"High intelligence makes communication and training easier", pet_type=pet_type))
    if owner_element in ['Earth', 'Water'] and independence <= 3:
        strengths.append(tx(lang, 'rs_4', f"Your nurturing nature meets their companionship needs perfectly", pet_type=pet_type))
    if owner_element in ['Fire', 'Air'] and energy_tier(energy) == 'active':
        strengths.append(tx(lang, 'rs_5', "Their active personality gives your shared days a quick, playful pace", pet_type=pet_type))

    # Challenges based on difficult aspects
    growth_aspects = [a for a in aspects if aspect_kind(a.get('aspect')) == 'growth']
    if aspects_scored and len(growth_aspects) >= 2:
        challenges.append(tx(lang, 'rc_1', "A few aspects are growth points: small, steady rituals help most", pet_type=pet_type))
    if energy_tier(energy) == 'active' and owner_element in ['Earth', 'Water']:
        challenges.append(tx(lang, 'rc_2', f"Their energy runs high: plan a little more movement into the day", pet_type=pet_type))
    if independence >= 4 and affection >= 3:
        challenges.append(tx(lang, 'rc_3', "Balancing closeness and space: let them choose the distance sometimes", pet_type=pet_type))
    if grooming >= 4:
        challenges.append(tx(lang, 'rc_4', f"A coat that likes daily brushing: a good excuse for ten quiet minutes together", pet_type=pet_type))
    if vocalization >= 4:
        challenges.append(tx(lang, 'rc_5', f"Lots of sounds: answering some of them turns noise into conversation", pet_type=pet_type))

    # Bonding activities based on element match
    if owner_element == 'Fire':
        activities.append(tx(lang, 'ra_fire_1', "Active play sessions that match your energetic nature", pet_type=pet_type))
        activities.append(tx(lang, 'ra_fire_2', "Exploring new spaces together - variety keeps you both engaged", pet_type=pet_type))
    elif owner_element == 'Earth':
        activities.append(tx(lang, 'ra_earth_1', "Consistent daily routines create security for both of you", pet_type=pet_type))
        activities.append(tx(lang, 'ra_earth_2', "Quiet bonding time with gentle grooming or massage", pet_type=pet_type))
    elif owner_element == 'Air':
        activities.append(tx(lang, 'ra_air_1', "Interactive puzzle toys and mental stimulation games", pet_type=pet_type))
        activities.append(tx(lang, 'ra_air_2', "Training sessions that stretch their clever mind", pet_type=pet_type))
    else:  # Water
        activities.append(tx(lang, 'ra_water_1', "Quiet cuddle sessions in cozy spots", pet_type=pet_type))
        activities.append(tx(lang, 'ra_water_2', "Gentle play that builds emotional trust", pet_type=pet_type))
    
    if energy_tier(energy) == 'active':
        if pet_type == 'dog':
            activities.append(tx(lang, 'ra_dog_1', "Daily vigorous walks or runs to burn energy", pet_type=pet_type))
            activities.append(tx(lang, 'ra_dog_2', "Fetch, tug, or agility games for physical exercise", pet_type=pet_type))
        else:
            activities.append(tx(lang, 'ra_cat_1', "Interactive wand toys for hunting simulation", pet_type=pet_type))
            activities.append(tx(lang, 'ra_cat_2', "Climbing and jumping games", pet_type=pet_type))

    # Communication tips
    if affection >= 4:
        comm_tips.append(tx(lang, 'rt_1', "Respond warmly to their affection - it builds trust", pet_type=pet_type))
    if independence >= 4:
        comm_tips.append(tx(lang, 'rt_2', "Let them initiate contact sometimes - respect their autonomy", pet_type=pet_type))
    if intelligence >= 4:
        comm_tips.append(tx(lang, 'rt_3', "Use consistent cues - they'll quickly learn your signals", pet_type=pet_type))
    if vocalization >= 4:
        if pet_type == 'cat':
            comm_tips.append(tx(lang, 'rt_cat_vocal', "Talk back to them - they enjoy 'conversations'", pet_type=pet_type))
        else:
            comm_tips.append(tx(lang, 'rt_dog_vocal', "Acknowledge their vocalizations - they're trying to communicate", pet_type=pet_type))
    comm_tips.append(tx(lang, 'rt_body', f"Watch their body language - {pet_label}s communicate volumes non-verbally", pet_type=pet_type))

    # Care routines based on breed needs
    if grooming >= 4:
        care_routines.append(tx(lang, 'rr_1', f"Daily brushing session - combine with bonding time", pet_type=pet_type))
    if grooming >= 3:
        care_routines.append(tx(lang, 'rr_2', "Short, gentle grooming sessions in calm moments", pet_type=pet_type))
    if energy_tier(energy) == 'active':
        if pet_type == 'dog':
            care_routines.append(tx(lang, 'rr_dog_ex', "Plenty of daily movement: walks, runs or games, whatever you both enjoy", pet_type=pet_type))
        else:
            care_routines.append(tx(lang, 'rr_cat_ex', "Multiple active play sessions throughout the day", pet_type=pet_type))
    care_routines.append(tx(lang, 'rr_water', "A quiet resting place that is always theirs", pet_type=pet_type))
    care_routines.append(tx(lang, 'rr_feed', "A predictable rhythm to the day: small events in the same order", pet_type=pet_type))
    if pet_type == 'cat':
        care_routines.append(tx(lang, 'rr_litter', "A private corner of their own, kept tidy and always in the same place", pet_type=pet_type))

    # Daily rituals
    daily_rituals.append(tx(lang, 'rd_1', "Morning greeting ritual - start the day with positive interaction", pet_type=pet_type))
    if affection >= 3:
        daily_rituals.append(tx(lang, 'rd_2', "Dedicated cuddle or quiet time before bed", pet_type=pet_type))
    if energy_tier(energy) != 'calm':
        daily_rituals.append(tx(lang, 'rd_3', "Scheduled playtime at the same time each day", pet_type=pet_type))
    if pet_type == 'dog':
        daily_rituals.append(tx(lang, 'rd_dog', "A regular walk with one new street each week", pet_type=pet_type))
    if intelligence >= 4:
        daily_rituals.append(tx(lang, 'rd_train', "Brief training session to keep their mind sharp", pet_type=pet_type))
    daily_rituals.append(tx(lang, 'rd_meal', "A homecoming ritual: the same short hello every time you walk in", pet_type=pet_type))

    return {
        'strengths_to_leverage': strengths[:5],
        'challenges_to_address': challenges[:4],
        'bonding_activities': activities[:6],
        'communication_tips': comm_tips[:5],
        'care_routines': care_routines[:6],
        'daily_rituals': daily_rituals[:6],
        'ideal_owner_traits': _get_ideal_owner_traits(owner_element, breed_data, pet_type)
    }

def _get_ideal_owner_traits(owner_element: str, breed_data: Dict, pet_type: str) -> List[str]:
    """Determine ideal owner traits based on breed needs."""
    lang = current_lang()
    traits = []
    
    if breed_data.get('energy_level', 3) >= 4:
        traits.append(tx(lang, 'io_1', "Active lifestyle", pet_type=pet_type))
    if breed_data.get('independence', 3) <= 2:
        traits.append(tx(lang, 'io_2', "Available for companionship", pet_type=pet_type))
    if breed_data.get('grooming_needs', 2) >= 4:
        traits.append(tx(lang, 'io_3', "Committed to regular grooming", pet_type=pet_type))
    if breed_data.get('intelligence', 3) >= 4:
        traits.append(tx(lang, 'io_4', "Enjoys mental enrichment activities", pet_type=pet_type))
    if pet_type == 'dog' and breed_data.get('trainability', 3) >= 4:
        traits.append(tx(lang, 'io_5', "Interested in training and bonding through learning", pet_type=pet_type))
    
    return traits if traits else [tx(lang, 'io_d1', "Patient", pet_type=pet_type), tx(lang, 'io_d2', "Loving", pet_type=pet_type), tx(lang, 'io_d3', "Consistent", pet_type=pet_type)]

def _generate_summary(score: float, pet_type: str) -> str:
    """Compatibility summary for a DISPLAY score (harmony index 60–100)."""
    lang = current_lang()
    pet_name = "cat" if pet_type == "cat" else "dog"

    band = scoring.band(score)
    if band == 'soulmates':
        return tx(lang, 'sum_90', f"You and your {pet_name} speak the same language, mostly without words. Protect what already works with one small daily ritual.", pet_type=pet_type)
    if band == 'natural':
        return tx(lang, 'sum_80', f"An easy rhythm between you and your {pet_name}, with room for surprises. Pick one ritual and let it deepen.", pet_type=pet_type)
    if band == 'growing':
        return tx(lang, 'sum_70', "Different styles, a real bond, and it grows with attention. The parts below show where your rhythms differ, with one bridge for each.", pet_type=pet_type)
    return tx(lang, 'sum_learning', f"Still learning each other: the most interesting chapter. Try one small experiment from below for a week, then see what changed. The number doesn't measure love, only how easily your rhythms fit.", pet_type=pet_type)

# =============================================================================
# COMPLETE SYNASTRY CALCULATION
# =============================================================================

def calculate_complete_pet_synastry(
    pet_type: str,
    owner_birth_date: datetime,
    owner_birth_time: Optional[str],
    owner_latitude: float,
    owner_longitude: float,
    owner_timezone_offset: float,
    pet_breed: str,
    pet_birth_month: Optional[int] = None,
    pet_birth_year: Optional[int] = None,
    pet_birth_day: Optional[int] = None,
    pet_birth_lat: float = 0.0,
    pet_birth_lon: float = 0.0,
    pet_timezone_offset: float = 0.0,
    pet_birth_date: Optional[str] = None,
    pet_birth_date_precision: Optional[str] = None,
    pet_birth_season: Optional[str] = None,
    pet_adoption_date: Optional[str] = None,
) -> Dict:
    """
    Complete pet-owner synastry calculation.
    Returns owner chart, pet chart, and synastry analysis.
    """
    from astro_calculator import calculate_natal_chart
    
    # Calculate owner's natal chart
    owner_chart = calculate_natal_chart(
        birth_date=owner_birth_date,
        birth_time=owner_birth_time,
        latitude=owner_latitude,
        longitude=owner_longitude,
        timezone_offset=owner_timezone_offset
    )
    owner_chart['birth_date'] = owner_birth_date.date().isoformat() if hasattr(owner_birth_date, 'date') else str(owner_birth_date)[:10]
    
    # Calculate pet's chart
    pet_chart = calculate_pet_chart(
        pet_type=pet_type,
        breed=pet_breed,
        birth_month=pet_birth_month,
        birth_year=pet_birth_year,
        birth_day=pet_birth_day,
        birth_location_lat=pet_birth_lat,
        birth_location_lon=pet_birth_lon,
        timezone_offset=pet_timezone_offset,
        birth_date=pet_birth_date,
        birth_date_precision=pet_birth_date_precision,
        birth_season=pet_birth_season,
        adoption_date=pet_adoption_date,
    )

    # Calculate synastry
    synastry = calculate_pet_owner_synastry(owner_chart, pet_chart)
    pet_chart.pop('birth', None)          # internal (date objects)
    
    return {
        'owner_chart': owner_chart,
        'pet_chart': pet_chart,
        'synastry': synastry
    }

# ─── Breed astrology derived from temperament (pet_model) ─────────────
# The hand-written element / ruling planet / compatible / challenging signs
# contradicted each other; they are now derived from the breed's measured
# temperament so every screen agrees. _BREED_FACTS keeps the raw ratings.
_RULER = {"Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon",
          "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus", "Scorpio": "Pluto",
          "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Uranus", "Pisces": "Neptune"}


def _derive_breed_astrology():
    facts = {}
    for kind, table in (("cat", CAT_BREEDS), ("dog", DOG_BREEDS)):
        facts[kind] = {}
        for name, b in table.items():
            facts[kind][name] = dict(b)
            el = pm.breed_element(b)
            comp, chall = pm.derived_signs(b)
            b["element_affinity"] = el
            b["compatible_signs"] = comp
            b["challenging_signs"] = chall
            b["ruling_planet"] = _RULER[next(s for s in comp if pm.ELEMENT[s] == el)] \
                if any(pm.ELEMENT[s] == el for s in comp) else _RULER[comp[0]]
    return facts


_BREED_FACTS = _derive_breed_astrology()


# Backwards compatibility aliases
calculate_cat_chart = lambda **kwargs: calculate_pet_chart(pet_type='cat', **kwargs)
calculate_cat_owner_synastry = calculate_pet_owner_synastry
get_available_cat_breeds = lambda: get_available_breeds('cat')


# ─── Breed names: display, search and free-text resolution ─────────────
import difflib as _difflib
import unicodedata as _ud


def norm_text(text: str) -> str:
    """Fold case, Turkish ı/İ, accents, ё and punctuation so 'Dalmaçyalı',
    'dalmacyali' and 'DALMAÇYALI' compare equal; Devanagari keeps its
    vowel signs and viramas."""
    t = str(text or '').replace('İ', 'i').replace('I', 'i').replace('ı', 'i').casefold()
    t = t.replace('ё', 'е')
    # Drop Latin/Cyrillic accents (U+0300–U+036F) but keep the vowel signs,
    # viramas and nuktas of Indic scripts (Mn/Mc) — 'लैब्राडोर' must stay
    # one word, not 'ल बर ड र'.
    t = ''.join(c for c in _ud.normalize('NFKD', t) if not ('\u0300' <= c <= '\u036f'))
    t = ''.join(c if c.isalnum() or _ud.category(c) in ('Mn', 'Mc') else ' ' for c in t)
    return _ud.normalize('NFC', ' '.join(t.split()))


def _build_breed_index() -> Dict[str, List[Tuple[str, str]]]:
    """pet_type → [(normalised term, breed id)], built once at import."""
    idx = {}
    for kind in PET_TYPES:
        rows = []
        for bid in get_breeds_for_pet_type(kind):
            terms = {bid, *(pi.BREED_NAMES.get(kind, {}).get(bid, ())), *pi.BREED_ALIASES.get(kind, {}).get(bid, ())}
            for t in terms:
                n = norm_text(t)
                if n:
                    rows.append((n, bid))
        idx[kind] = rows
    return idx


_BREED_INDEX = _build_breed_index()
_EXACT = {k: {} for k in PET_TYPES}
for _k, _rows in _BREED_INDEX.items():
    for _n, _b in _rows:
        _EXACT[_k].setdefault(_n, _b)        # first breed wins (ids come first)


def resolve_breed(pet_type: str, text: str) -> str:
    """Breed id for an id, a display name in any language or a known synonym; '' if none."""
    if not text:
        return ''
    breeds = get_breeds_for_pet_type(pet_type)
    if text in breeds:
        return text
    return _EXACT.get(pet_type, {}).get(norm_text(text), '')


def _within_one_edit(a: str, b: str) -> bool:
    """Damerau–Levenshtein distance ≤ 1 (one insertion, deletion,
    substitution or swap of neighbours), O(len)."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    i = 0
    while i < min(la, lb) and a[i] == b[i]:
        i += 1
    if la == lb:
        return (a[i + 1:] == b[i + 1:]
                or (i + 1 < la and a[i] == b[i + 1] and a[i + 1] == b[i] and a[i + 2:] == b[i + 2:]))
    return a[i + 1:] == b[i:] if la > lb else a[i:] == b[i + 1:]


def search_breeds(pet_type: str, query: str, limit: int = 10) -> List[str]:
    """Breed ids ranked for a free-text query: exact > prefix > word prefix >
    substring > close spelling. Deterministic (ties by id)."""
    q = norm_text(query)
    if not q:
        return []
    best: Dict[str, float] = {}
    for n, bid in _BREED_INDEX.get(pet_type, []):
        if n == q:
            sc = 100
        elif n.startswith(q):
            sc = 80
        elif any(w.startswith(q) for w in n.split()):
            sc = 70
        elif q in n:
            sc = 60
        elif len(q) >= 4 and _within_one_edit(q, n):
            sc = 55                       # one typo away ("dalmatyali", "huskey")
        else:
            r = _difflib.SequenceMatcher(None, q, n).ratio()
            sc = 50 * r if r >= 0.72 else 0
        if sc > best.get(bid, 0):
            best[bid] = sc
    ranked = sorted(best.items(), key=lambda kv: (-kv[1], kv[0]))
    return [b for b, _ in ranked[:limit]]
