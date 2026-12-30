"""
Dynamic Pet Compatibility Recommendations
Based on Owner's Sun, Moon, and Ascendant signs
"""

from i18n import current_lang
from locales import localized
import pet_i18n as pi
from pet_i18n import tx

# Pet breed recommendations based on zodiac signs
PET_COMPATIBILITY_MATRIX = {
    # Fire Signs (Aries, Leo, Sagittarius) - Active, energetic pets
    'Aries': {
        'ideal_cat_breeds': ['Bengal', 'Abyssinian', 'Siamese', 'Turkish Angora', 'Oriental'],
        'ideal_dog_breeds': ['Jack Russell Terrier', 'Australian Shepherd', 'Border Collie', 'Vizsla', 'Australian Cattle Dog'],
        'bonding_style': 'Active play partner who enjoys high-energy activities and adventures together. Thrives on spontaneous bonding through exciting experiences.',
        'care_approach': 'Dynamic care style with emphasis on physical exercise and mental stimulation. Keeps routines flexible and adapts quickly to pet\'s needs.'
    },
    'Leo': {
        'ideal_cat_breeds': ['Maine Coon', 'Persian', 'Ragdoll', 'British Shorthair', 'Norwegian Forest Cat'],
        'ideal_dog_breeds': ['Golden Retriever', 'Labrador Retriever', 'German Shepherd', 'Pomeranian', 'Cavalier King Charles Spaniel'],
        'bonding_style': 'Loves being the center of their pet\'s world and enjoys showing off their companion. Creates warm, affectionate bonds through generous attention.',
        'care_approach': 'Generous, warm care: favourite toys, a special spot of their own, photos and plenty of praise. You make sure your pet knows they are seen, and you are proud of every small achievement.'
    },
    'Sagittarius': {
        'ideal_cat_breeds': ['Abyssinian', 'Bengal', 'Turkish Van', 'Somali', 'Ocicat'],
        'ideal_dog_breeds': ['Labrador Retriever', 'Golden Retriever', 'Australian Shepherd', 'Siberian Husky', 'Weimaraner'],
        'bonding_style': 'Adventure buddy who enjoys exploring outdoors and trying new experiences together. Bonds through shared discoveries and freedom.',
        'care_approach': 'Freedom-loving approach that encourages pet independence. Emphasizes outdoor activities, travel, and varied experiences.'
    },
    
    # Earth Signs (Taurus, Virgo, Capricorn) - Calm, loyal pets
    'Taurus': {
        'ideal_cat_breeds': ['British Shorthair', 'Ragdoll', 'Persian', 'Exotic Shorthair', 'Burmese'],
        'ideal_dog_breeds': ['Bulldog', 'Basset Hound', 'Cavalier King Charles Spaniel', 'Newfoundland', 'Saint Bernard'],
        'bonding_style': 'Steady, reliable companion who enjoys quiet bonding time and physical comfort. Forms deep, lasting attachments through consistency.',
        'care_approach': 'Consistent, reliable care focused on comfort, routine, and quality. Invests in cozy spaces and unhurried time together. Values stability.'
    },
    'Virgo': {
        'ideal_cat_breeds': ['Russian Blue', 'Chartreux', 'British Shorthair', 'Scottish Fold', 'Korat'],
        'ideal_dog_breeds': ['Poodle', 'Border Collie', 'Shetland Sheepdog', 'Australian Cattle Dog', 'Miniature Schnauzer'],
        'bonding_style': 'Focuses on attentive care, tidy routines, and training. Bonds through attentive service and meeting practical needs.',
        'care_approach': 'Methodical, detail-minded care with attention to cleanliness and comfort. Keeps tidy schedules and notes on their favourite things.'
    },
    'Capricorn': {
        'ideal_cat_breeds': ['Scottish Fold', 'British Shorthair', 'Russian Blue', 'Norwegian Forest Cat', 'Chartreux'],
        'ideal_dog_breeds': ['German Shepherd', 'Rottweiler', 'Doberman Pinscher', 'Great Dane', 'Bernese Mountain Dog'],
        'bonding_style': 'Structured relationship with clear boundaries and expectations. Bonds through reliable routines and earned trust.',
        'care_approach': 'Disciplined care with long-term planning. Invests in quality training and steady routines. Goal-oriented pet parenting.'
    },
    
    # Air Signs (Gemini, Libra, Aquarius) - Social, intelligent pets
    'Gemini': {
        'ideal_cat_breeds': ['Siamese', 'Oriental', 'Burmese', 'Cornish Rex', 'Devon Rex'],
        'ideal_dog_breeds': ['Border Collie', 'Papillon', 'Shetland Sheepdog', 'Australian Shepherd', 'Jack Russell Terrier'],
        'bonding_style': 'Communicative relationship with emphasis on mental stimulation and playful interaction. Enjoys teaching tricks and games.',
        'care_approach': 'Varied activities and brain games keep things interesting. Loves interactive toys and puzzle feeders. Social pet playdates.'
    },
    'Libra': {
        'ideal_cat_breeds': ['Ragdoll', 'Birman', 'Himalayan', 'Persian', 'British Longhair'],
        'ideal_dog_breeds': ['Golden Retriever', 'Cavalier King Charles Spaniel', 'Bichon Frise', 'Maltese', 'Cocker Spaniel'],
        'bonding_style': 'Harmonious partnership based on mutual affection and balance. Creates peaceful, beautiful environment for bonding.',
        'care_approach': 'Aesthetic care emphasizing beauty and comfort. Seeks harmony in routines. Considers pet\'s preferences in decision-making.'
    },
    'Aquarius': {
        'ideal_cat_breeds': ['Sphynx', 'Cornish Rex', 'Devon Rex', 'Peterbald', 'Oriental'],
        'ideal_dog_breeds': ['Australian Shepherd', 'Border Collie', 'Siberian Husky', 'Basenji', 'Xoloitzcuintli'],
        'bonding_style': 'Unique friendship based on mutual respect and independence. Values pet\'s individual personality and quirks.',
        'care_approach': 'Innovative care methods respecting pet\'s individual nature. Open to unconventional approaches and rescue animals.'
    },
    
    # Water Signs (Cancer, Scorpio, Pisces) - Emotional, intuitive pets
    'Cancer': {
        'ideal_cat_breeds': ['Ragdoll', 'Maine Coon', 'Birman', 'Himalayan', 'British Longhair'],
        'ideal_dog_breeds': ['Golden Retriever', 'Labrador Retriever', 'Cavalier King Charles Spaniel', 'Bernese Mountain Dog', 'Newfoundland'],
        'bonding_style': 'Forms deep emotional bonds and treats pets like family members. Highly nurturing and protective of their companions.',
        'care_approach': 'Nurturing, emotionally attentive care. Creates safe, cozy home environment. Highly responsive to pet\'s feelings and moods.'
    },
    'Scorpio': {
        'ideal_cat_breeds': ['Bombay', 'Siamese', 'Bengal', 'Abyssinian', 'Oriental'],
        'ideal_dog_breeds': ['German Shepherd', 'Rottweiler', 'Doberman Pinscher', 'Belgian Malinois', 'Akita'],
        'bonding_style': 'Intense, loyal bond with deep mutual understanding. Forms exclusive, protective relationship with strong emotional connection.',
        'care_approach': 'Devoted care with attention to subtle needs and preferences. Reads pet\'s emotions instinctively. Fiercely protective.'
    },
    'Pisces': {
        'ideal_cat_breeds': ['Ragdoll', 'Birman', 'Persian', 'Himalayan', 'Scottish Fold'],
        'ideal_dog_breeds': ['Golden Retriever', 'Cavalier King Charles Spaniel', 'Maltese', 'Bichon Frise', 'Cocker Spaniel'],
        'bonding_style': 'Intuitive, empathetic connection with emotional understanding. Bonds through shared feelings and gentle companionship.',
        'care_approach': 'Intuitive care based on emotional connection and empathy. Highly sensitive to pet\'s needs. Creates peaceful, calming environment.'
    }
}


def _matrix(lang: str) -> dict:
    """The matrix with bonding_style / care_approach in `lang` (breed names stay as they are)."""
    return localized(PET_COMPATIBILITY_MATRIX, 'pet_compatibility', 'PET_COMPATIBILITY_MATRIX', lang)


def get_ideal_pet_types(sun_sign: str, moon_sign: str = None, ascendant: str = None) -> str:
    """
    Get ideal pet types based on person's chart
    Prioritizes Sun sign, considers Moon and Ascendant for refinement
    """
    lang = current_lang()
    if sun_sign not in PET_COMPATIBILITY_MATRIX:
        return tx(lang, 'pc_ideal_none', "Pets that match your unique energy and lifestyle")
    
    # Derived from the same rules as pet synastry (pet_model), so a breed
    # recommended here is never "challenging" on the synastry screen.
    import pet_model as pm
    from pet_synastry import CAT_BREEDS, DOG_BREEDS
    generic = ("Mixed Breed", "Domestic Shorthair", "Domestic Longhair", "Unknown / Stray",
               "Tekir (Tabby)", "Calico", "Tuxedo", "Smoke", "Tortoiseshell",
               "Mixed Breed Dog", "Street Dog / Stray")
    cat_breeds = pm.best_breeds_for_sign(sun_sign, CAT_BREEDS, 3, exclude=generic)
    dog_breeds = pm.best_breeds_for_sign(sun_sign, DOG_BREEDS, 3, exclude=generic)
    
    return tx(lang, 'pc_ideal',
              f"Cats: {', '.join(cat_breeds)}. Dogs: {', '.join(dog_breeds)}. These breeds naturally resonate with your {sun_sign} energy.",
              cats=pi.join_list(lang, [pi.inline_breed(lang, pi.breed_name(lang, "cat", b)) for b in cat_breeds]),
              dogs=pi.join_list(lang, [pi.inline_breed(lang, pi.breed_name(lang, "dog", b)) for b in dog_breeds]),
              sign=pi.sign_name(lang, sun_sign))


def get_bonding_style(sun_sign: str, moon_sign: str = None) -> str:
    """Get bonding style based on Sun (main) and Moon (emotional) signs"""
    lang = current_lang()
    if sun_sign not in PET_COMPATIBILITY_MATRIX:
        return tx(lang, 'pc_bond_none', "Forms meaningful connections based on mutual respect and understanding")
    
    return _matrix(lang)[sun_sign]['bonding_style']


def get_care_approach(sun_sign: str, moon_sign: str = None) -> str:
    """Get care approach based on Sun sign primarily"""
    lang = current_lang()
    if sun_sign not in PET_COMPATIBILITY_MATRIX:
        return tx(lang, 'pc_care_none', "Caring approach based on understanding and compassion")
    
    return _matrix(lang)[sun_sign]['care_approach']


def get_all_pet_recommendations(sun_sign: str, moon_sign: str, ascendant: str) -> dict:
    """Get comprehensive pet recommendations for a person's chart"""
    return {
        "ideal_pets": get_ideal_pet_types(sun_sign, moon_sign, ascendant),
        "bonding_style": get_bonding_style(sun_sign, moon_sign),
        "care_approach": get_care_approach(sun_sign, moon_sign)
    }
