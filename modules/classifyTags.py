import re
from collections import defaultdict
from typing import List, Dict, Tuple, Optional, Set

# Test: Define priority tags that should always come first
PRIORITY_TAGS = [
	'1girl', '2girls', '3girls', '4girls', '5girls', '6+girls', 'multiple_girls', '1other',
	'1boy', '2boys', '3boys', '4boys', '5boys', '6+boys', 'multiple_boys',
	'male_focus', 'female_focus', 'other_focus'
]
categories = {
'Explicit':['sex', '69', 'paizuri', 'cum', 'precum', 'areola_slip', 'hetero', 'erection', 'oral', 'fellatio', 'yaoi', 'ejaculation', 'ejaculating', 'masturbation', 'handjob', 'bulge', 'rape', '_rape', 'doggystyle', 'threesome', 'missionary', 'object_insertion', 'nipple', 'nipples', 'pussy', 'anus', 'penis', 'groin', 'testicles', 'testicle', 'anal', 'cameltoe', 'areolae', 'dildo', 'clitoris', 'top-down_bottom-up', 'gag', 'groping', 'gagged', 'gangbang', 'orgasm', 'femdom', 'incest', 'bukkake', 'breast_out', 'vaginal', 'vagina', 'public_indecency', 'breast_sucking', 'folded', 'cunnilingus', '_cunnilingus', 'foreskin', 'bestiality', 'footjob', 'uterus', 'womb', 'flaccid', 'defloration', 'butt_plug', 'cowgirl_position', 'reverse_cowgirl_position', 'squatting_cowgirl_position', 'reverse_upright_straddle', 'irrumatio', 'deepthroat', 'pokephilia', 'gaping', 'orgy', 'cleft_of_venus', 'futanari', 'futasub', 'futa', 'cumdrip', 'fingering', 'vibrator', 'partially_visible_vulva', 'penetration', 'penetrated', 'cumshot', 'exhibitionism', 'breast_milk', 'grinding', 'clitoral', 'urethra', 'phimosis', 'cervix', 'impregnation', 'tribadism', 'molestation', 'pubic_hair', 'clothed_female_nude_male', 'clothed_male_nude_female', 'clothed_female_nude_female', 'clothed_male_nude_male', 'sex_machine', 'milking_machine', 'ovum', 'chikan', 'pussy_juice_drip_through_clothes', 'ejaculating_while_penetrated', 'suspended_congress', 'reverse_suspended_congress', 'spread_pussy_under_clothes', 'anilingus', 'reach-around', 'humping', 'consensual_tentacles', 'tentacle_pit', 'cum_in_'],
'Appearance Status':['backless', 'bandaged_neck', 'bleeding', 'blood', '_blood', 'blush', 'body_writing', 'bodypaint', 'bottomless', 'breath', 'bruise', 'butt_crack', 'cold', 'covered_mouth', 'crack', 'cross-section', 'crotchless', 'crying', 'curvy', 'cuts', 'dirty', 'dripping', 'drunk', 'from_mouth', 'glowing', 'hairy', 'halterneck', 'hot', 'injury', 'latex', 'leather', 'levitation', 'lipstick_mark', '_markings', 'makeup', 'mole', 'moles', 'no_bra', 'nosebleed', 'nude', 'outfit', 'pantylines', 'peeing', 'piercing', '_piercing', 'piercings', 'pregnant', 'public_nudity', 'reverse', '_skin', '_submerged', 'saliva', 'scar', 'scratches', 'see-through', 'shadow', 'shibari', 'sideless', 'skindentation', 'sleeping', 'tan', 'soap_bubbles', 'steam', 'steaming_body', 'stitches', 'sweat', 'sweatdrop', 'sweaty', 'tanlines', 'tattoo', 'tattoo', 'tears', 'topless', 'transparent', 'trefoil', 'trembling', 'veins', 'visible_air', 'wardrobe_malfunction', 'wet', 'x-ray', 'unconscious', 'handprint'],
'Action Pose':['afloat', 'afterimage', 'against_fourth_wall', 'against_wall', 'aiming', 'all_fours',"another's_mouth",'arm_', 'arm_support', 'arms_', 'arms_behind_back', 'asphyxiation', 'attack', 'back', 'ballet', 'bara', 'bathing', 'battle', 'bdsm', 'beckoning', 'bent_over', 'bite_mark', 'biting', 'bondage', 'breast_suppress', 'breathing', 'burning', 'bust_cup', 'carry', 'carrying', 'caught', 'chained', 'cheek_squash', 'chewing', 'cigarette', 'clapping', 'closed_eye', 'come_hither', 'cooking', 'covering', 'cuddling', 'dancing', '_docking', 'destruction', 'dorsiflexion', 'dreaming', 'dressing', 'drinking', 'driving', 'dropping', 'eating', 'exercise', 'expansion', 'exposure', 'facing', 'failure', 'fallen_down', 'falling', 'feeding', 'fetal_position', 'fighting', 'finger_on_trigger', 'finger_to_cheek', 'finger_to_mouth', 'firing', 'fishing', 'flashing', 'fleeing', 'flexible', 'flexing', 'floating', 'flying', 'fourth_wall', 'freediving', 'frogtie', '_grab', 'girl_on_top', 'giving', 'grabbing', 'grabbing_', 'gymnastics', '_hold', 'hadanugi_dousa', 'hairdressing', 'hand_', 'hand_on', 'hand_on_wall', 'hands_', 'headpat', 'hiding', 'holding', 'hug', 'hugging', 'imagining', 'in_container', 'in_mouth', 'in_palm', 'jealous', 'jumping', 'kabedon', 'kicking', 'kiss', 'kissing', 'kneeling', '_lift', 'lactation', 'laundry', 'licking', 'lifted_by_self', 'looking', 'lowleg', 'lying', 'melting', 'midair', 'moaning', '_open', 'on_back', 'on_bed', 'on_ground', 'on_lap', 'on_one_knee', 'one_eye_closed', 'open_', 'over_mouth', 'own_mouth', '_peek', '_pose', '_press', '_pull', 'padding', 'paint', 'painting_(action)', 'palms_together', 'pee', 'peeking', 'pervert', 'petting', 'pigeon-toed', 'piggyback', 'pinching', 'pinky_out', 'pinned', 'plantar_flexion', 'planted', 'playing', 'pocky', 'pointing', 'poke', 'poking', 'pouring', 'pov', 'praying', 'presenting', 'profanity', 'pulled_by_self', 'pulling', 'pump_action', 'punching', '_rest', 'raised', 'reaching', 'reading', 'reclining', 'reverse_grip', 'riding', 'running', '_slip', 'salute', 'screaming', 'seiza', 'selfie', 'sewing', 'shaking', 'shoe_dangle', 'shopping', 'shouting', 'showering', 'shushing', 'singing', 'sitting', 'slapping', 'smell', 'smelling', 'smoking', 'smother', 'solo', 'spanked', 'spill', 'spilling', 'spinning', 'splashing', 'split', 'squatting', 'squeezed', 'breasts_squeezed_together', 'standing', 'standing_on_', 'staring', 'straddling', 'strangling', 'stretching', 'surfing', 'suspension', 'swimming', 'talking', 'teardrop', 'tearing_clothes', 'throwing', 'tied_up', 'tiptoes', 'toe_scrunch', 'toothbrush', 'trigger_discipline', 'tripping', 'tsundere', 'turning_head', 'twitching', 'two-handed', 'tying', '_up', 'unbuttoned', 'undressed', 'undressing', 'unsheathed', 'unsheathing', 'unzipped', 'unzipping', 'upright_straddle', 'v', 'V', 'vore', '_wielding', 'wading', 'walk-in', 'walking', 'wariza', 'waving', 'wedgie', 'wrestling', 'writing', 'yawning', 'yokozuwari', '_conscious', 'massage', 'struggling', 'shrugging', 'drugged', 'tentacles_under_clothes', 'restrained_by_tentacles', 'tentacles_around_arms', 'tentacles_around_legs', 'restrained_legs', 'restrained_tail', 'restrained_arms', 'tentacles_on_female', 'archery', 'cleaning', 'tempura', 'facepalm', 'sadism'],
'Headwear':['antennae', 'antlers', 'aura', 'bandaged_head', 'bandana', 'bandeau', 'beanie', 'beanie', 'beret', 'bespectacled', 'blindfold', 'bonnet', '_cap', 'circlet', 'crown', '_drill', '_drills', 'diadem', '_eyewear', 'ear_covers', 'ear_ornament', 'ear_tag', 'earbuds', 'earclip', 'earmuffs', 'earphones', 'earpiece', 'earring', 'earrings', 'eyeliner', 'eyepatch', 'eyewear_on_head', 'facial', 'fedora', 'glasses', 'goggles', '_headwear', 'hachimaki', 'hair_', 'hair_bobbles', 'hair_ornament', 'hair_rings', 'hair_tie', 'hairband', 'hairclip', 'hairpin', 'hairpods', 'halo', 'hat', 'head-mounted_display', 'head_wreath', 'headband', 'headdress', 'headgear', 'headphones', 'headpiece', 'headset', 'helm', 'helmet', 'hood', 'kabuto_(helmet)', 'kanzashi', '_mask', 'maid_headdress', 'mask', 'mask', 'mechanical_ears', 'mechanical_eye', 'mechanical_horns', 'mob_cap', 'monocle', 'neck_ruff', 'nightcap', 'on_head', 'pince-nez', 'qingdai_guanmao', 'scarf_over_mouth', 'scrunchie', 'sunglasses',"tam_o'_shanter",'tate_eboshi', 'tiara', 'topknot', 'turban', 'veil', 'visor', 'wig', 'mitre', 'tricorne', 'bicorne'],
'Handwear':['arm_warmers', 'armband', 'armlet', 'bandaged_arm', 'bandaged_fingers', 'bandaged_hand', 'bandaged_wrist', 'bangle', 'bracelet', 'bracelets', 'bracer', 'cuffs', 'elbow_pads', '_gauntlets', '_glove', '_gloves', 'gauntlets', 'gloves', 'kote', 'kurokote', 'mechanical_arm', 'mechanical_arms', 'mechanical_hands', 'mittens', 'mitts', 'nail_polish', 'prosthetic_arm', 'wrist_cuffs', 'wrist_guards', 'wristband', 'yugake'],
'One-Piece Outfit':['bodystocking', 'bodysuit', 'dress', 'furisode', 'gown', 'hanfu', 'jumpsuit', 'kimono', 'leotard', 'microdress', 'one-piece', 'overalls', 'robe', 'spacesuit', 'sundress', 'yukata'],
'Upper Body Clothing':['aiguillette', 'apron', '_apron', 'armor', '_armor', 'ascot', 'babydoll', 'bikini', '_bikini', 'blazer', '_blazer', 'blouse', '_blouse', 'bowtie', '_bowtie', 'bra', '_bra', 'breast_curtain', 'breast_curtains', 'breast_pocket', 'breastplate', 'bustier', 'camisole', 'cape', 'capelet', 'cardigan', 'center_opening', 'chemise', 'chest_jewel', 'choker', 'cloak', 'coat', 'coattails', 'collar', '_collar', 'corset', 'criss-cross_halter', 'crop_top', 'dougi', 'feather_boa', 'gakuran', 'hagoromo', 'hanten_(clothes)', 'haori', 'harem_pants', 'harness', 'hoodie', 'jacket', '_jacket', 'japanese_clothes', 'kappougi', 'kariginu', 'lapels', 'lingerie', '_lingerie', 'maid', 'mechanical_wings', 'mizu_happi', 'muneate', 'neckerchief', 'necktie', 'negligee', 'nightgown', 'pajamas', '_pajamas', 'pauldron', 'pauldrons', 'plunging_neckline', 'raincoat', 'rei_no_himo', 'sailor_collar', 'sarashi', 'scarf', 'serafuku', 'shawl', 'shirt', 'shoulder_', 'sleepwear', 'sleeve', 'sleeveless', 'sleeves', '_sleeves', 'sode', 'spaghetti_strap', 'sportswear', 'strapless', 'suit', 'sundress', 'suspenders', 'sweater', 'swimsuit', '_top', '_torso', 't-shirt', 'tabard', 'tailcoat', 'tank_top', 'tasuki', 'tie_clip', 'tunic', 'turtleneck', 'tuxedo', '_uniform', 'undershirt', 'uniform', 'v-neck', 'vambraces', 'vest', 'waistcoat'],
'Lower Body Clothing':['bare_hips', 'bloomers', 'briefs', 'buruma', 'crotch_seam', 'cutoffs', 'denim', 'faulds', 'fundoshi', 'g-string', 'garter_straps', 'hakama', 'hip_vent', 'jeans', 'knee_pads', 'loincloth', 'mechanical_tail', 'microskirt', 'miniskirt', 'overskirt', 'panties', 'pants', 'pantsu', 'panty_straps', 'pelvic_curtain', 'petticoat', 'sarong', 'shorts', 'side_slit', 'skirt', 'sweatpants', 'swim_trunks', 'thong', 'underwear', 'waist_cape'],
'Foot & Legwear':['anklet', 'bandaged_leg', 'boot', 'boots', '_footwear', 'flats', 'flip-flops', 'geta', 'greaves', '_heels', 'kneehigh', 'kneehighs', '_legwear', 'leg_warmers', 'leggings', 'loafers', 'mary_janes', 'mechanical_legs', 'okobo', 'over-kneehighs', 'pantyhose', 'prosthetic_leg', 'pumps', '_shoe', '_sock', 'sandals', 'shoes', 'skates', 'slippers', 'sneakers', 'socks', 'spikes', 'tabi', 'tengu-geta', 'thigh_strap', 'thighhighs', 'uwabaki', 'zouri', 'legband', 'ankleband'],
'Other Accessories':['alternate_', 'anklet', 'badge', 'beads', 'belt', 'belts', 'bow', '_bow', 'brooch', 'buckle', 'button', 'buttons', '_clothes', '_costume', '_cutout', 'casual', 'charm', 'clothes_writing', 'clothing_aside', 'costume', 'cow_print', 'cross', 'd-pad', 'double-breasted', 'drawstring', 'epaulettes', 'fabric', 'fishnets', 'floral_print', 'formal', 'frills', '_garter', 'gem', 'holster', 'jewelry', '_knot', 'lace', 'lanyard', 'leash', 'magatama', 'mechanical_parts', 'medal', 'medallion', 'naked_bandage', 'necklace', '_ornament', '(ornament)', 'o-ring', 'obi', 'obiage', 'obijime', '_pin', '_print', 'padlock', 'patterned_clothing', 'pendant', 'piercing', 'plaid', 'pocket', 'polka_dot', 'pom_pom_(clothes)', 'pom_pom_(clothes)', 'pouch', 'ribbon', '_ribbon', '_stripe', '_stripes', 'sash', 'shackles', 'shimenawa', 'shrug_(clothing)', 'skin_tight', 'spandex', 'strap', 'sweatband', '_trim', 'tassel', 'zettai_ryouiki', 'zipper'],
'Facial Expression':['ahegao', 'anger_vein', 'angry', 'annoyed', 'confused', 'drooling', 'embarrassed', 'expressionless', 'eye_contact', '_face', 'frown', 'fucked_silly', 'furrowed_brow', 'glaring', 'gloom_(expression)', 'grimace', 'grin', 'happy', 'jitome', 'laughing', '_mouth', 'nervous', 'notice_lines', 'o_o', 'parted_lips', 'pout', 'puff_of_air', 'restrained', 'sad', 'sanpaku', 'scared', 'scowl', 'serious', 'shaded_face', 'shy', 'sigh', 'sleepy', 'smile', 'smirk', 'smug', 'snot', 'spoken_ellipsis', 'spoken_exclamation_mark', 'spoken_interrobang', 'spoken_question_mark', 'squiggle', 'surprised', 'tareme', 'tearing_up', 'thinking', 'tongue', 'tongue_out', 'torogao', 'tsurime', 'turn_pale', 'wide-eyed', 'wince', 'worried', 'heartbeat'],
'Facial Emoji':['!!', '!', '!?', '+++', '+_+', '...', '...?', '._.', '03:00', '0_0', ':/', ':3', ':<', ':>', ':>=', ':d', ':i', ':o', ':p', ':q', ':t', ':x', ':|', ';(', ';)', ';3', ';d', ';o', ';p', ';q', '=_=', '>:(', '>:)', '>_<', '>_o', '>o<', '?', '??', '@_@', '\\m/', '\n/', '\\o/', '\\||/', '^^^', '^_^', 'c:', 'd:', 'o_o', 'o3o', 'u_u', 'w', 'x', 'x_x', 'xd', 'zzz', '|_|'],
'Head':['afro', 'ahoge', 'animal_ear_fluff', '_bangs', '_bun', 'bald', 'beard', 'blunt_bangs', 'blunt_ends', 'bob_cut', 'bowl_cut', 'braid', 'braids', 'buzz_cut', 'circle_cut', 'colored_tips', 'cowlick', 'dot_nose', 'dreadlocks', '_ear', '_ears', '_eye', '_eyes', 'enpera', 'eyeball', 'eyebrow', 'eyebrow_cut', 'eyebrows', 'eyelashes', 'eyeshadow', 'faceless', 'facepaint', 'facial_mark', 'fang', 'forehead', 'freckles', 'goatee', '_hair', 'very_long_hair', 'hair_bun', 'hair_flaps', 'hair_intakes', 'hair_tubes', 'tentacle_hair', '_horn', '_horns', 'half_updo', 'head_tilt', 'heterochromia', 'hime_cut', 'hime_cut', 'horns', '_in_eye', 'inverted_bob', 'kemonomimi_mode', 'lips', 'mascara', 'mohawk', 'mouth_', 'mustache', 'nose', 'one-eyed', 'one_eye', 'one_side_up', '_pupils', 'parted_bangs', 'pompadour', 'ponytail', 'ringlets', '_sclera', 'sideburns', 'sidecut', 'sidelock', 'sidelocks', 'skull', 'snout', 'stubble', 'swept_bangs', 'tails', 'teeth', 'third_eye', 'twintails', 'two_side_up', 'undercut', 'updo', 'v-shaped_eyebrows', 'whiskers'],
'Hands':['_arm', '_arms', 'claws', '_finger', '_fingers', 'fingernails', '_hand', '_nail', '_nails', 'palms', 'rings', 'thumbs_up'],
'Upper Body':['abs', 'armpit', 'armpits', 'backboob', 'belly', 'biceps', 'breast_rest', 'breasts', 'button_gap', 'cleavage', 'collarbone', 'dimples_of_venus', 'downblouse', 'flat_chest', 'linea_alba', 'median_furrow', 'midriff', 'nape', 'navel', 'pectorals', 'ribs', '_shoulder', '_shoulders', 'shoulder_blades', 'sideboob', 'sidetail', 'spine', 'stomach', 'strap_gap', 'toned', 'underboob', 'underbust'],
'Lower Body':['ankles', 'ass', 'barefoot', 'crotch', 'feet', 'highleg', 'hip_bones', 'hooves', 'kneepits', 'knees', 'legs', 'soles', 'tail', 'thigh_gap', 'thighlet', 'thighs', 'toenail', 'toenails', 'toes', 'wide_hips'],
'Creature':['(animal)', 'anglerfish', 'animal', 'bear', 'bee', 'bird', 'bug', 'butterfly', 'cat', 'chick', 'chicken', 'chinese_zodiac', 'clownfish', 'coral', 'crab', 'creature', 'crow', 'dog', 'dove', 'dragon', 'duck', 'eagle', 'fish', 'fish', 'fox', 'fox', 'frog', 'frog', 'goldfish', 'hamster', 'horse', 'jellyfish', 'ladybug', 'lion', 'mouse', 'octopus', 'owl', 'panda', 'penguin', 'pig', 'pigeon', 'rabbit', 'rooster', 'seagull', 'shark', 'sheep', 'shrimp', 'snail', 'snake', 'squid', 'starfish', 'tanuki', 'tentacles', 'goo_tentacles', 'plant_tentacles', 'crotch_tentacles', 'mechanical_tentacles', 'squidward_tentacles', 'suction_tentacles', 'penis_tentacles', 'translucent_tentacles', 'back_tentacles', 'red_tentacles', 'green_tentacles', 'blue_tentacles', 'black_tentacles', 'pink_tentacles', 'purple_tentacles', 'face_tentacles', 'tentacles_everywhere', 'milking_tentacles', 'tiger', 'turtle', 'weasel', 'whale', 'wolf', 'parrot', 'sparrow', 'unicorn'],
'Plant':['bamboo', 'bouquet', 'branch', 'bush', 'cherry_blossoms', 'clover', 'daisy', '(flower)', 'flower', 'flower', 'gourd', 'hibiscus', 'holly', 'hydrangea', 'leaf', 'lily_pad', 'lotus', 'moss', 'palm_leaf', 'palm_tree', 'petals', 'plant', 'plum_blossoms', 'rose', 'spider_lily', 'sunflower', 'thorns', 'tree', 'tulip', 'vines', 'wisteria', 'acorn'],
'Food':['apple', 'baguette', 'banana', 'baozi', 'beans', 'bento', 'berry', 'blueberry', 'bread', 'broccoli', 'burger', 'cabbage', 'cake', 'candy', 'carrot', 'cheese', 'cherry', 'chili_pepper', 'chocolate', 'coconut', 'cookie', 'corn', 'cream', 'crepe', 'cucumber', 'cucumber', 'cupcake', 'curry', 'dango', 'dessert', 'doughnut', 'egg', 'eggplant', '_(food)', '_(fruit)', 'food', 'french_fries', 'fruit', 'grapes', 'ice_cream', 'icing', 'lemon', 'lettuce', 'lollipop', 'macaron', 'mandarin_orange', 'meat', 'melon', 'mochi', 'mushroom', 'noodles', 'omelet', 'omurice', 'onigiri', 'onion', 'pancake', 'parfait', 'pasties', 'pastry', 'peach', 'pineapple', 'pizza', 'popsicle', 'potato', 'pudding', 'pumpkin', 'radish', 'ramen', 'raspberry', 'rice', 'roasted_sweet_potato', 'sandwich', 'sausage', 'seaweed', 'skewer', 'spitroast', 'spring_onion', 'strawberry', 'sushi', 'sweet_potato', 'sweets', 'taiyaki', 'takoyaki', 'tamagoyaki', 'tempurakanbea', 'toast', 'tomato', 'vegetable', 'wagashi', 'wagashi', 'watermelon', 'jam', 'popcorn'],
'Beverage':['alcohol', 'beer', 'coffee', 'cola', 'drink', 'juice', 'juice_box', 'milk', 'sake', 'soda', 'tea', '_tea', 'whiskey', 'wine', 'cocktail'],
'Music':['band', 'baton_(conducting)', 'beamed', 'cello', 'concert', 'drum', 'drumsticks', 'eighth_note', 'flute', 'guitar', 'harp', 'horn', '(instrument)', 'idol', 'instrument', 'k-pop', 'lyre', '(music)', 'megaphone', 'microphone', 'music', 'musical_note', 'phonograph', 'piano', 'plectrum', 'quarter_note', 'recorder', 'sixteenth_note', 'sound_effects', 'trumpet', 'utaite', 'violin', 'whistle'],
'Weapons & Equipment':['ammunition', 'arrow_(projectile)', 'axe', 'bandolier', 'baseball_bat', 'beretta_92', 'bolt_action', 'bomb', 'bullet', 'bullpup', 'cannon', 'chainsaw', 'crossbow', 'dagger', 'energy_sword', 'explosive', 'fighter_jet', 'gohei', 'grenade', 'gun', 'hammer', 'handgun', 'holstered', 'jet', 'katana', 'knife', 'kunai', 'lance', 'mallet', 'nata_(tool)', 'polearm', 'quiver', 'rapier', 'revolver', 'rifle', 'rocket_launcher', 'scabbard', 'scope', 'scythe', 'sheath', 'sheathed', 'shield', 'shotgun', 'shuriken', 'spear', 'staff', 'suppressor', 'sword', 'tank', 'tantou', 'torpedo', 'trident', '(weapon)', 'wand', 'weapon', 'whip', 'yumi_(bow)', 'h&k_hk416', 'rocket_launcher', 'heckler_&_koch', '_weapon'],
'Vehicles':['aircraft', 'airplane', 'bicycle', 'boat', 'car', 'caterpillar_tracks', 'flight_deck', 'helicopter', 'motor_vehicle', 'motorcycle', 'ship', 'spacecraft', 'spoiler_(automobile)', 'train', 'truck', 'watercraft', 'wheel', 'wheelbarrow', 'wheelchair', 'inflatable_raft'],
'Buildings':['apartment', 'aquarium', 'architecture', 'balcony', 'building', 'cafe', 'castle', 'church', 'gym', 'hallway', 'hospital', 'house', 'library', '(place)', 'porch', 'restaurant', 'restroom', 'rooftop', 'shop', 'skyscraper', 'stadium', 'stage', 'temple', 'toilet', 'tower', 'train_station', 'veranda'],
'Indoor':['bath', 'bathroom', 'bathtub', 'bed', 'bed_sheet', 'bedroom', 'blanket', 'bookshelf', 'carpet', 'ceiling', 'chair', 'chalkboard', 'classroom', 'counter', 'cupboard', 'curtains', 'cushion', 'dakimakura', 'desk', 'door', 'doorway', 'drawer', '_floor', 'floor', 'futon', 'indoors', 'interior', 'kitchen', 'kotatsu', 'locker', 'mirror', 'pillow', 'room', 'rug', 'school_desk', 'shelf', 'shouji', 'sink', 'sliding_doors', 'stairs', 'stool', 'storeroom', 'table', 'tatami', 'throne', 'window', 'windowsill', 'bathhouse', 'chest_of_drawers'],
'Outdoor':['alley', 'arch', 'beach', 'bridge', 'bus_stop', 'bush', 'cave', '(city)', 'city', 'cliff', 'crescent', 'crosswalk', 'day', 'desert', 'fence', 'ferris_wheel', 'field', 'forest', 'grass', 'graveyard', 'hill', 'lake', 'lamppost', 'moon', 'mountain', 'night', 'ocean', 'onsen', 'outdoors', 'path', 'pool', 'poolside', 'railing', 'railroad', 'river', 'road', 'rock', 'sand', 'shore', 'sky', 'smokestack', 'snow', 'snowball', 'snowman', 'street', 'sun', 'sunlight', 'sunset', 'tent', 'torii', 'town', 'tree', 'turret', 'utility_pole', 'valley', 'village', 'waterfall'],
'Objects':['anchor', 'android', 'armchair', '(bottle)', 'backpack', 'bag', 'ball', 'balloon', 'bandages', 'bandaid', 'bandaids', 'banknote', 'banner', 'barcode', 'barrel', 'baseball', 'basket', 'basketball', 'beachball', 'bell', 'bench', 'binoculars', 'board_game', 'bone', 'book', 'bottle', 'bowl', 'box', 'box_art', 'briefcase', 'broom', 'bucket', '(chess)', '(computer)', '(computing)', '(container)', 'cage', 'calligraphy_brush', 'camera', 'can', 'candle', 'candlestand', 'cane', 'card', 'cartridge', 'cellphone', 'chain', 'chandelier', 'chess', 'chess_piece', 'choko_(cup)', 'chopsticks', 'cigar', 'clipboard', 'clock', 'clothesline', 'coin', 'comb', 'computer', 'condom', 'controller', 'cosmetics', 'couch', 'cowbell', 'crazy_straw', 'cup', 'cutting_board', 'dice', 'digital_media_player', 'doll', 'drawing_tablet', 'drinking_straw', 'easel', 'electric_fan', 'emblem', 'envelope', 'eraser', 'feathers', 'figure', 'fire', 'fishing_rod', 'flag', 'flask', 'folding_fan', 'fork', 'frying_pan', '(gemstone)', 'game_console', 'gears', 'gemstone', 'gift', 'glass', 'glowstick', 'gold', 'handbag', 'handcuffs', 'handheld_game_console', 'hose', 'id_card', 'innertube', 'iphone',"jack-o'-lantern",'jar', 'joystick', 'key', 'keychain', 'kiseru', 'ladder', 'ladle', 'lamp', 'lantern', 'laptop', 'letter', 'letterboxed', 'lifebuoy', 'lipstick', 'liquid', 'lock', 'lotion', '_machine', 'map', 'marker', 'model_kit', 'money', 'monitor', 'mop', 'mug', 'needle', 'newspaper', 'nintendo', 'nintendo_switch', 'notebook', '(object)', 'ofuda', 'orb', 'origami', '(playing_card)', 'pack', 'paddle', 'paintbrush', 'pan', 'paper', 'parasol', 'patch', 'pc', 'pen', 'pencil', 'pencil', 'pendant_watch', 'phone', 'pill', 'pinwheel', 'plate', 'playstation', 'pocket_watch', 'pointer', 'poke_ball', 'pole', 'quill', 'racket', 'randoseru', 'remote_control', 'ring', 'rope', 'sack', 'saddle', 'sakazuki', 'satchel', 'saucer', 'scissors', 'scroll', 'seashell', 'seatbelt', 'shell', 'shide', 'shopping_cart', 'shovel', 'shower_head', 'silk', 'sketchbook', 'smartphone', 'soap', 'sparkler', 'spatula', 'speaker', 'spoon', 'statue', 'stethoscope', 'stick', 'sticker', 'stopwatch', 'string', 'stuffed_', 'stylus', 'suction_cups', 'suitcase', 'surfboard', 'syringe', 'talisman', 'tanzaku', 'tape', 'teacup', 'teapot', 'teddy_bear', 'television', 'test_tube', 'tiles', 'tokkuri', 'tombstone', 'torch', 'towel', 'toy', 'traffic_cone', 'tray', 'treasure_chest', 'uchiwa', 'umbrella', 'vase', 'vial', 'video_game', 'viewfinder', 'volleyball', 'wallet', 'watch', 'watch', 'whisk', 'whiteboard', 'wreath', 'wrench', 'wristwatch', 'yunomi', 'ace_of_hearts', 'inkwell', 'compass', 'ipod', 'sunscreen', 'rocket', 'cobblestone'],
'Character Design':['+boys', '+girls', '1other', '39', '_boys', '_challenge', '_connection', '_female', '_fur', '_girls', '_interface', '_male', '_man', '_person', 'abyssal_ship', 'age_difference', 'aged_down', 'aged_up', 'albino', 'alien', 'alternate_muscle_size', 'ambiguous_gender', 'amputee', 'androgynous', 'angel', 'animalization', 'ass-to-ass', 'assault_visor', 'au_ra', 'baby', 'bartender', 'beak', 'bishounen', 'borrowed_character', 'boxers', 'boy', 'breast_envy', 'breathing_fire', 'bride', 'broken', 'brother_and_sister', 'brothers', 'camouflage', 'cheating_(relationship)', 'cheerleader', 'chibi', 'child', 'clone', 'command_spell', 'comparison', 'contemporary', 'corpse', 'corruption', 'cosplay', 'couple', 'creature_and_personification', 'crossdressing', 'crossover', 'cyberpunk', 'cyborg', 'cyclops', 'damaged', 'dancer', 'danmaku', 'darkness', 'death', 'defeat', 'demon', 'disembodied_', 'draph', 'drone', 'duel', 'dwarf', 'egyptian', 'electricity', 'elezen', 'elf', 'enmaided', 'erune', 'everyone', 'evolutionary_line', 'expressions', 'fairy', 'family', 'fangs', 'fantasy', 'fashion', 'fat', 'father_and_daughter', 'father_and_son', 'fewer_digits', 'fins', 'flashback', 'fluffy', 'fumo_(doll)', 'furry', 'fusion', 'fuuin_no_tsue', 'gameplay_mechanics', 'genderswap', 'ghost', 'giant', 'giantess', 'gibson_les_paul', 'girl', 'goblin', 'groom', 'guro', 'gyaru', 'habit', 'harem', 'harpy', 'harvin', 'heads_together', 'health_bar', 'height_difference', 'hitodama', 'horror_(theme)', 'humanization', 'husband_and_wife', 'hydrokinesis', 'hypnosis', 'hyur', 'idol', 'insignia', 'instant_loss', 'interracial', 'interspecies', 'japari_bun', 'jeweled_branch_of_hourai', 'jiangshi', 'jirai_kei', 'joints', 'karakasa_obake', 'keyhole', 'kitsune', 'knight', 'kodona', 'kogal', 'kyuubi', 'lamia', 'left-handed', 'loli', 'lolita', 'look-alike', 'machinery', 'magic', 'male_focus', 'manly', 'matching_outfits', 'mature_female', 'mecha', 'mermaid', 'meta', 'miko', 'milestone_celebration', 'military', 'mind_control', 'miniboy', 'minigirl',"miqo'te",'monster', 'monsterification', 'mother_and_daughter', 'mother_and_son', 'multiple_others', 'muscular', 'nanodesu_(phrase)', 'narrow_waist', 'nekomata', 'netorare', 'ninja', 'no_humans', 'nontraditional', 'nun', 'nurse', 'object_namesake', 'obliques', 'office_lady', 'old', 'on_body', 'onee-shota', 'oni', 'orc', 'others', 'otoko_no_ko', 'oversized_object', 'paint_splatter', 'pantyshot', 'pawpads', 'persona', 'personality', 'personification', 'pet_play', 'petite', 'pirate', 'playboy_bunny', 'player_2', 'plugsuit', 'plump', 'poi', 'pokemon', 'police', 'policewoman', 'pom_pom_(cheerleading)', 'princess', 'prosthesis', 'pun', 'puppet', 'race_queen', 'radio_antenna', 'real_life_insert', 'redesign', 'reverse_trap', 'rigging', 'robot', 'rod_of_remorse', 'sailor', 'salaryman', 'samurai', 'sangvis_ferri', 'scales', 'scene_reference', 'school', 'sheikah', 'shota', 'shrine', 'siblings', 'side-by-side', 'sidesaddle', 'sisters', 'size_difference', 'skeleton', 'skinny', 'slave', 'slime_(substance)', 'soldier', 'spiked_shell', 'spokencharacter', 'steampunk', 'streetwear', 'striker_unit', 'strongman', 'submerged', 'suggestive', 'super_saiyan', 'superhero', 'surreal', 'take_your_pick', 'tall', 'talons', 'taur', 'teacher', 'team_rocket', 'three-dimensional_maneuver_gear', 'time_paradox', 'tomboy', 'traditional_youkai', 'transformation', 'trick_or_treat', 'tusks', 'twins', 'ufo', 'under_covers', 'v-fin', 'v-fin', 'vampire', 'virtual_youtuber', 'waitress', 'watching_television', 'wedding', 'what', 'when_you_see_it', 'wife_and_wife', 'wing', 'wings', 'witch', 'world_war_ii', 'yandere', 'year_of', 'yes', 'yin_yang', 'yordle',"you're_doing_it_wrong",'you_gonna_get_raped', 'yukkuri_shiteitte_ne', 'yuri', 'zombie', '(alice_in_wonderland)', '(arknights)', '(blue_archive)', '(cosplay)', '(creature)', '(emblem)', '(evangelion)', '(fate)', '(fate/stay_night)', '(ff11)', '(fire_emblem)', '(genshin_impact)', '(grimm)', '(houseki_no_kuni)', '(hyouka)', '(idolmaster)', '(jojo)', '(kancolle)', '(kantai_collection)', '(kill_la_kill)', '(league_of_legends)', '(legends)', '(lyomsnpmp)', '(machimazo)', '(madoka_magica)', '(mecha)', '(meme)', '(nier:automata)', '(organ)', '(overwatch)', '(pokemon)', '(project_moon)', '(project_sekai)', '(sao)', '(senran_kagura)', '(splatoon)', '(touhou)', '(tsukumo_sana)', '(youkai_watch)', '(yu-gi-oh!_gx)', '(zelda)', 'sextuplets', 'imperial_japanese_army', 'extra_faces', '_miku'],
'Composition':['abstract', 'anime_coloring', 'animification', 'back-to-back', 'bad_anatomy', 'blurry', 'border', 'bound', 'cameo', 'cheek-to-cheek', 'chromatic_aberration', 'close-up', 'collage', 'color_guide', 'colorful', 'comic', 'contrapposto', 'cover', 'cowboy_shot', 'crosshatching', 'depth_of_field', 'dominatrix', 'dutch_angle', '_focus', 'face-to-face', 'fake_screenshot', 'film_grain', 'fisheye', 'flat_color', 'foreshortening', 'from_above', 'from_behind', 'from_below', 'from_side', 'full_body', 'glitch', 'greyscale', 'halftone', 'head_only', 'heads-up_display', 'high_contrast', 'horizon', '_inset', 'inset', 'jaggy_lines', '1koma', '2koma', '3koma', '4koma', '5koma', 'leaning', 'leaning_forward', 'leaning_to_the_side', 'left-to-right_manga', 'lens_flare', 'limited_palette', 'lineart', 'lineup', 'lower_body', '(medium)', 'marker_(medium)', 'meme', 'mixed_media', 'monochrome', 'multiple_views', 'muted_color', 'oekaki', 'on_side', 'out_of_frame', 'outline', 'painting', 'parody', 'partially_colored', 'partially_underwater_shot', 'perspective', 'photorealistic', 'picture_frame', 'pillarboxed', 'portrait', 'poster_(object)', 'product_placement', 'profile', 'realistic', 'recording', 'retro_artstyle', '(style)', '_style', 'sandwiched', 'science_fiction', 'sepia', 'shikishi', 'side-by-side', 'sideways', 'sideways_glance', 'silhouette', 'sketch', 'spot_color', 'still_life', 'straight-on', 'symmetry', '(texture)', 'tachi-e', 'taking_picture', 'tegaki', 'too_many', 'traditional_media', 'turnaround', 'underwater', 'upper_body', 'upside-down', 'upskirt', 'variations', 'wide_shot', '_design', 'symbolism', 'rounded_corners', 'surrounded'],
'Season':['akeome', 'anniversary', 'autumn', 'birthday', 'christmas', '_day', 'festival', 'halloween', 'kotoyoro', 'nengajou', 'new_year', 'spring_(season)', 'summer', 'tanabata', 'valentine', 'winter'],
'Background':['simple_background', '_background', 'backlighting', 'bloom', 'bokeh', 'brick_wall', 'bubble', 'cable', 'caustics', 'cityscape', 'cloud', 'confetti', 'constellation', 'contrail', 'crowd', 'crystal', 'dark', 'debris', 'dusk', 'dust', 'egasumi', 'embers', 'emphasis_lines', 'energy', 'evening', 'explosion', 'fireworks', 'fog', 'footprints', 'glint', 'graffiti', 'ice', 'industrial_pipe', 'landscape', 'light', 'light_particles', 'light_rays', 'lightning', 'lights', 'moonlight', 'motion_blur', 'motion_lines', 'mountainous_horizon', 'nature', '(planet)', 'pagoda', 'people', 'pillar', 'planet', 'power_lines', 'puddle', 'rain', 'rainbow', 'reflection', 'ripples', 'rubble', 'ruins', 'scenery', 'shade', 'shooting_star', 'sidelighting', 'smoke', 'snowflakes', 'snowing', 'space', 'sparkle', 'sparks', 'speed_lines', 'spider_web', 'spotlight', 'star_(sky)', 'stone_wall', 'sunbeam', 'sunburst', 'sunrise', '_theme', 'tile_wall', 'twilight', 'wall_clock', 'wall_of_text', 'water', 'waves', 'wind', 'wire', 'wooden_wall', 'lighthouse'],
'Patterns':['arrow', 'bass_clef', 'blank_censor', 'circle', 'cube', 'heart', 'hexagon', 'hexagram', 'light_censor', '(pattern)', 'pattern', 'pentagram', 'roman_numeral', '(shape)', '(symbol)', 'shape', 'sign', 'symbol', 'tally', 'treble_clef', 'triangle', 'tube', 'yagasuri'],
'Censored':['blur_censor', '_censor', '_censoring', 'censored', 'character_censor', 'convenient', 'hair_censor', 'heart_censor', 'identity_censor', 'maebari', 'novelty_censor', 'soap_censor', 'steam_censor', 'tail_censor', 'uncensored'],
'Misc':['2007', '2008', '2009', '2010', '2011', '2012', '2013', '2014', '2015', '2016', '2017', '2018', '2019', '2020', '2021', '2022', '2023', '2024', 'artist', 'artist_name', 'artistic_error', 'asian', '(company)', 'character_name', 'content_rating', 'copyright', 'cover_page', 'dated', 'english_text', 'japan', 'layer', 'logo', 'name', 'numbered', 'page_number', 'pixiv_id', 'language', 'reference_sheet', 'signature', 'speech_bubble', 'subtitled', 'text', 'thank_you', 'typo', 'username', 'wallpaper', 'watermark', 'web_address', 'screwdriver', 'translated'],
'Quality Tags':['masterpiece', '_quality', 'highres', 'absurdres', 'ultra-detailed', 'lowres']}


class TagCleaner:
	"""Handles tag cleaning and normalization operations."""
	
	@staticmethod
	def clean_raw_tags(tag_string: str) -> List[str]:
		"""
		Clean raw tags by removing question marks, numbers, and normalizing format.
		
		Args:
			tag_string: Raw tags string with potential ? and numbers
			
		Returns:
			List of cleaned tags
		"""
		if not tag_string:
			return []
		
		# Split by common delimiters
		delimiters = r'[,\n\r\.!?]+'
		raw_tags = re.split(delimiters, tag_string)
		
		cleaned_tags = []
		
		for tag in raw_tags:
			tag = tag.strip()
			if not tag:
				continue
				
			# Remove question marks
			tag = tag.replace('?', '')
			# Test
			# Remove standalone numbers (4+ digit IDs) but keep numbers that are part of tags
			# This removes "123456" but keeps "3girls", "1boy", and years like "2025"..
			# First, remove patterns like "tag 123456" or "123456 tag" (excluding years)
			tag = re.sub(r'\s+(?!19\d{2}|20\d{2})\d{4,}\b|\b(?!19\d{2}|20\d{2})\d{4,}\s+', ' ', tag)
			# Then remove any remaining standalone numbers (excluding years and 3-digit numbers)
			tag = re.sub(r'\b(?!19\d{2}|20\d{2})\d{4,}\b', '', tag)
			# Finally, remove any remaining 5+ digit numbers that might be attached to tags
			tag = re.sub(r'\b\w+\d{5,}\b|\b\d{5,}\w+\b', lambda m: re.sub(r'\d{5,}', '', m.group()), tag)
			
			# Clean up extra spaces
			tag = re.sub(r'\s+', ' ', tag).strip()
			
			if tag:  # Only add if tag is not empty after cleaning
				cleaned_tags.append(tag)
		
		return cleaned_tags
	
	@staticmethod
	def normalize_tag(tag: str) -> str:
		"""
		Normalize tag by converting spaces/hyphens to underscores.
		
		Args:
			tag: Raw tag string
			
		Returns:
			Normalized tag string
		"""
		return re.sub(r'[-\s]+', '_', tag.strip())
	
	@staticmethod
	def format_tags_for_display(tags: List[str]) -> str:
		"""
		Format tags as a comma-separated string for display.
		
		Args:
			tags: List of tags
			
		Returns:
			Comma-separated string
		"""
		return ', '.join(tags)


class CategoryMatcher:
	"""Optimized category matching using trie data structure."""
	
	def __init__(self, categories_dict: Dict[str, List[str]]):
		"""Initialize with categories dictionary."""
		self.categories = categories_dict
		self._build_lookup_tables()
	
	def _build_lookup_tables(self):
		"""Build efficient lookup tables for category matching."""
		self.tag_to_category = {}
		self.priority_set = set(PRIORITY_TAGS)
		affixes = []
		
		# Build direct lookup table
		for category, tags in self.categories.items():
			for tag in tags:
				self.tag_to_category[tag] = category
				# Also add escaped version for matching
				if '(' in tag or ')' in tag:
					escaped_tag = tag.replace('(', '\\(').replace(')', '\\)')
					self.tag_to_category[escaped_tag] = category
				if tag.startswith('_') and len(tag) > 2:
					affixes.append((tag, category))
		# Longer patterns win so "_eyes" matches before "_eye".
		self.affixes = sorted(affixes, key=lambda item: len(item[0]), reverse=True)
	
	def find_category(self, tag: str) -> Optional[str]:
		"""
		Find the category for a given tag.
		
		Args:
			tag: Tag to categorize
			
		Returns:
			Category name or None if not found
		"""
		if not tag:
			return None

		normalized_tag = _canonical_tag(tag)
		for candidate in (tag, normalized_tag):
			if candidate in self.tag_to_category:
				return self.tag_to_category[candidate]

		# Match whole tokens only. A sliding substring search treated "hat" as
		# a hit inside unrelated words such as "chat".
		if '_' in normalized_tag:
			for part in normalized_tag.split('_'):
				if len(part) > 2 and part in self.tag_to_category:
					return self.tag_to_category[part]

		padded = f"_{normalized_tag}"
		for pattern, category in self.affixes:
			if pattern in padded:
				return category
		
		return None


class TagClassifier:
	"""Main tag classification engine."""
	
	def __init__(self, categories_dict: Dict[str, List[str]] = None):
		"""
		Initialize the classifier.
		
		Args:
			categories_dict: Dictionary of categories and their tags
		"""
		self.categories = categories_dict or categories
		self.matcher = CategoryMatcher(self.categories)
		self.priority_set = set(PRIORITY_TAGS)
	
	def extract_special_tags(self, tags: List[str], character_tags: Optional[Dict] = None) -> Tuple[List[str], List[str], List[str]]:
		"""
		Extract priority and character tags from the tags list.
		
		Args:
			tags: List of all tags
			character_tags: Dictionary of character tags with confidence scores
			
		Returns:
			Tuple of (priority_tags, character_tag_names, remaining_tags)
		"""
		priority_tags_found = []
		character_tag_names = list(character_tags.keys()) if character_tags else []
		character_keys = {_canonical_tag(name) for name in character_tag_names}
		remaining_tags = []
		
		for tag in tags:
			canonical = _canonical_tag(tag)
			if tag in self.priority_set or canonical in self.priority_set:
				priority_tags_found.append(tag)
			elif canonical in character_keys:
				continue
			else:
				remaining_tags.append(tag)
		
		return priority_tags_found, character_tag_names, remaining_tags
	
	def classify_tags(self, tags: List[str], character_tags: Optional[Dict] = None) -> Dict[str, List[str]]:
		"""
		Classify tags into categories.
		
		Args:
			tags: List of tags to classify
			character_tags: Dictionary of character tags with confidence scores
			
		Returns:
			Dictionary with categories as keys and tag lists as values
		"""
		# Extract special tags first
		priority_tags, character_tag_names, remaining_tags = self.extract_special_tags(tags, character_tags)
		
		# Classify remaining tags
		categorized = defaultdict(list)
		uncategorized = []
		
		character_keys = {_canonical_tag(name) for name in character_tag_names}
		for tag in remaining_tags:
			# Skip character tags as they're handled separately
			if _canonical_tag(tag) in character_keys:
				continue
			
			category = self.matcher.find_category(tag)
			if category:
				categorized[category].append(tag)
			else:
				uncategorized.append(tag)
		
		# Build result dictionary
		result = {}
		
		# Add special categories if they have content
		if priority_tags:
			result['Subject'] = priority_tags
		
		if character_tag_names:
			result['Character Name'] = character_tag_names
		
		# Add categorized tags
		for category in self.categories.keys():
			if category in categorized and categorized[category]:
				result[category] = categorized[category]
		
		# Add uncategorized tags if any
		if uncategorized:
			result['Other'] = uncategorized
		
		return result
	
	def get_ordered_tags_string(self, tags: List[str], character_tags: Optional[Dict] = None) -> str:
		"""
		Get tags ordered by priority and categories as a string.
		
		Args:
			tags: List of tags to order
			character_tags: Dictionary of character tags with confidence scores
			
		Returns:
			Ordered comma-separated string
		"""
		# Extract special tags
		priority_tags, character_tag_names, remaining_tags = self.extract_special_tags(tags, character_tags)
		
		# Classify remaining tags
		categorized = defaultdict(list)
		uncategorized = []
		
		character_keys = {_canonical_tag(name) for name in character_tag_names}
		for tag in remaining_tags:
			if _canonical_tag(tag) in character_keys:
				continue
			
			category = self.matcher.find_category(tag)
			if category and category != 'Uncategorized':
				categorized[category].append(tag)
			else:
				uncategorized.append(tag)
		
		# Build ordered result
		result_parts = []
		
		# 1. Add priority subject tags first
		result_parts.extend(priority_tags)
		
		# 2. Add character tags next
		result_parts.extend(character_tag_names)
		
		# 3. Add categorized tags in category order
		for category in self.categories.keys():
			if category in categorized and categorized[category]:
				result_parts.extend(categorized[category])
		
		# 4. Add uncategorized tags at the end
		result_parts.extend(uncategorized)
		
		# Process tags for display
		processed_tags = []
		for tag in result_parts:
			processed_tag = tag.replace('_', ' ').replace('\\(', '(').replace('\\)', ')')
			processed_tags.append(processed_tag)
		
		return ', '.join(processed_tags)


class TagFormatter:
	"""Handles output formatting for different display types."""
	
	@staticmethod
	def format_for_display(categorized_tags: Dict[str, List[str]]) -> str:
		"""
		Format categorized tags as a display string.
		
		Args:
			categorized_tags: Dictionary of categorized tags
			
		Returns:
			Formatted string for display
		"""
		result_parts = []
		
		# Order categories for display
		display_order = ['Subject', 'Characters'] + [cat for cat in categories.keys() if cat not in ['Subject', 'Characters']] + ['Uncategorized']
		
		for category in display_order:
			if category in categorized_tags and categorized_tags[category]:
				# Process tags for display
				processed_tags = []
				for tag in categorized_tags[category]:
					processed_tag = tag.replace('_', ' ').replace('\\(', '(').replace('\\)', ')')
					processed_tags.append(processed_tag)
				
				result_parts.extend(processed_tags)
		
		return ', '.join(result_parts)
	
	@staticmethod
	def format_for_json(categorized_tags: Dict[str, List[str]]) -> Dict[str, List[str]]:
		"""
		Format categorized tags as JSON-compatible dictionary.
		
		Args:
			categorized_tags: Dictionary of categorized tags
			
		Returns:
			JSON-compatible dictionary
		"""
		json_result = {}
		
		for category, tags in categorized_tags.items():
			if tags:
				# Process tags for display
				processed_tags = []
				for tag in tags:
					processed_tag = tag.replace('_', ' ').replace('\\(', '(').replace('\\)', ')')
					processed_tags.append(processed_tag)
				
				json_result[category] = processed_tags
		
		return json_result


def _canonical_tag(tag: str) -> str:
	"""Compare tags whether they use spaces, underscores, or escaped parentheses."""
	if not tag:
		return ''
	return TagCleaner.normalize_tag(str(tag).replace('\\', ''))


# ---------------------------------------------------------------------------
# Semantic ordering
#
# The old categorizer followed the huge categories dictionary, which produced
# output such as "1girl, transparent background, solo, ...".  This layer keeps
# the dictionary as a fallback, but sorts tags into the groups a person reads
# naturally: subject, series/character, pose, background, hair, headwear,
# clothing, eyes, expression, food.
# ---------------------------------------------------------------------------

SEMANTIC_RANK = {
	'Subject': 0,
	'Series / Copyright': 10,
	'Character': 20,
	'Solo / Count': 30,
	'Background': 40,
	'Composition': 45,
	'Hair': 50,
	'Head': 55,
	'Headwear': 60,
	'Appearance': 65,
	'Accessories': 70,
	'Upper Body Clothing': 72,
	'One-Piece Outfit': 74,
	'Patterns': 76,
	'Lower Body Clothing': 80,
	'Foot & Legwear': 82,
	'Handwear': 84,
	'Eyes': 90,
	'Body': 92,
	'Pose': 100,
	'Expression': 110,
	'Food & Drink': 120,
	'Creature': 122,
	'Environment': 124,
	'Object': 126,
	'Meta': 128,
	'Other': 130,
	'Explicit': 200,
}

# Common tags get a small nudge so the result reads like a person would order
# them (plain bow before pink bow, hair colour before hair style, and so on).
TAG_SUBRANK = {
	'blonde_hair': 0, 'brown_hair': 0, 'black_hair': 0, 'white_hair': 0,
	'silver_hair': 0, 'red_hair': 0, 'blue_hair': 0, 'pink_hair': 0,
	'short_hair': 1, 'medium_hair': 1, 'long_hair': 1, 'very_long_hair': 1,
	'two_side_up': 2, 'twintails': 3, 'ponytail': 4, 'ahoge': 5,
	'bow': 0, 'pink_bow': 1, 'ribbon': 2, 'hair_ribbon': 3,
	'sweater': 0, 'school_uniform': 1, 'plaid': 2, 'skirt': 3, 'plaid_skirt': 4,
	'smile': 0, 'open_mouth': 1,
	'food': 0, 'candy': 1, 'lollipop': 2,
}

HAIR_WORDS = (
	'hair', 'ahoge', 'twintails', 'two_side_up', 'ponytail', 'bangs', 'braid',
	'braids', 'bob_cut', 'updo', 'sidelocks', 'sideburns', 'hime_cut',
	'hair_intakes', 'hair_flaps', 'hair_tubes', 'cowlick', 'dreadlocks',
	'ringlets', 'hair_bun', 'hair_rings', 'parted_bangs', 'blunt_bangs',
	'colored_tips', 'single_hair_strand',
)
EYE_WORDS = (
	'eye', 'eyes', 'sclera', 'pupil', 'pupils', 'iris', 'eyelashes',
	'eyebrows', 'heterochromia', 'eyeliner', 'eyeshadow',
)
PATTERN_WORDS = (
	'plaid', 'stripe', 'striped', 'checkered', 'polka_dot', 'floral',
	'pattern', 'print',
)
CLOTHING_WORDS = (
	'sweater', 'shirt', 'jacket', 'coat', 'hoodie', 'blouse', 'dress',
	'kimono', 'uniform', 'skirt', 'pants', 'shorts', 'socks', 'boots',
	'shoes', 'gloves', 'hat', 'cap', 'scarf',
)
SOLO_TAGS = {
	'solo', 'multiple_girls', 'multiple_boys', 'multiple_others',
	'female_focus', 'male_focus', 'other_focus',
}

CATEGORY_GROUPS = {
	'Explicit': 'Explicit',
	'Appearance Status': 'Appearance',
	'Action Pose': 'Pose',
	'Headwear': 'Headwear',
	'Upper Body Clothing': 'Upper Body Clothing',
	'Lower Body Clothing': 'Lower Body Clothing',
	'One-Piece Outfit': 'One-Piece Outfit',
	'Foot & Legwear': 'Foot & Legwear',
	'Handwear': 'Handwear',
	'Other Accessories': 'Accessories',
	'Facial Expression': 'Expression',
	'Head': 'Head',
	'Hands': 'Accessories',
	'Upper Body': 'Body',
	'Lower Body': 'Body',
	'Creature': 'Creature',
	'Plant': 'Environment',
	'Food': 'Food & Drink',
	'Beverage': 'Food & Drink',
	'Music': 'Object',
	'Weapons & Equipment': 'Object',
	'Vehicles': 'Object',
	'Buildings': 'Background',
	'Indoor': 'Background',
	'Outdoor': 'Background',
	'Objects': 'Object',
	'Character Design': 'Other',
	'Composition': 'Composition',
	'Season': 'Background',
	'Background': 'Background',
	'Patterns': 'Patterns',
	'Censored': 'Other',
	'Misc': 'Other',
	'Quality Tags': 'Meta',
}


def _series_hints(tag_string: str) -> Set[str]:
	"""Tags such as "little busters! school uniform" carry the series on the left."""
	hints: Set[str] = set()
	for chunk in re.split(r'[,\n\r]+', str(tag_string or '')):
		if '!' not in chunk:
			continue
		left = chunk.split('!', 1)[0].strip().rstrip('?').strip()
		if left:
			hints.add(_canonical_tag(left))
	return hints


def _display_tag(tag: str) -> str:
	text = str(tag or '').replace('\\', '').replace('_', ' ')
	text = re.sub(r'\s+', ' ', text).strip()
	return text.replace('\\(', '(').replace('\\)', ')')


class SemanticTagger:
	def __init__(self, categories_dict: Optional[Dict[str, List[str]]] = None):
		self.matcher = CategoryMatcher(categories_dict or categories)
		self.priority_set = set(PRIORITY_TAGS)

	def _group(self, tag: str, character_keys: Set[str], series_hints: Set[str]) -> str:
		canonical = _canonical_tag(tag)
		if not canonical:
			return 'Other'
		if canonical in character_keys:
			return 'Character'
		if canonical in series_hints or re.search(r'\((series|franchise)\)$', canonical):
			return 'Series / Copyright'
		if canonical in self.priority_set:
			return 'Subject'
		if canonical in SOLO_TAGS or re.match(r'^\d+\+?(girl|boy|other)s?$', canonical):
			return 'Solo / Count'
		category = self.matcher.find_category(tag) or ''
		if 'background' in canonical:
			return 'Background'
		if category == 'Head':
			if any(word in canonical for word in HAIR_WORDS):
				return 'Hair'
			if any(word in canonical for word in EYE_WORDS):
				return 'Eyes'
			return 'Head'
		if category == 'Other Accessories' or category == 'Hands':
			if 'skirt' in canonical or 'pants' in canonical or 'shorts' in canonical:
				return 'Lower Body Clothing'
			if any(word in canonical for word in PATTERN_WORDS):
				return 'Patterns'
			return 'Accessories'
		if category == 'Character Design':
			if 'uniform' in canonical:
				return 'One-Piece Outfit'
			return 'Other'
		if category in CATEGORY_GROUPS:
			return CATEGORY_GROUPS[category]
		if 'uniform' in canonical or 'dress' in canonical or 'kimono' in canonical:
			return 'One-Piece Outfit'
		if 'skirt' in canonical or 'pants' in canonical or 'shorts' in canonical:
			return 'Lower Body Clothing'
		if any(word in canonical for word in PATTERN_WORDS):
			return 'Patterns'
		if any(word in canonical for word in CLOTHING_WORDS):
			return 'Upper Body Clothing'
		if any(word in canonical for word in HAIR_WORDS):
			return 'Hair'
		if any(word in canonical for word in EYE_WORDS):
			return 'Eyes'
		return 'Other'

	def _entries(self, cleaned_tags: List[str], character_tags: Optional[Dict] = None, series_hints: Optional[Set[str]] = None):
		character_keys = {_canonical_tag(name) for name in (character_tags or {})}
		hints = series_hints or set()
		seen: Set[str] = set()
		entries = []
		for index, tag in enumerate(cleaned_tags):
			canonical = _canonical_tag(tag)
			if not canonical or canonical in seen or canonical in character_keys:
				continue
			seen.add(canonical)
			group = self._group(tag, character_keys, hints)
			entries.append((SEMANTIC_RANK.get(group, 130), TAG_SUBRANK.get(canonical, 500), index, tag, group))
		for index, name in enumerate((character_tags or {}).keys()):
			canonical = _canonical_tag(name)
			if not canonical or canonical in seen:
				continue
			seen.add(canonical)
			entries.append((SEMANTIC_RANK['Character'], TAG_SUBRANK.get(canonical, 500), index, name, 'Character'))
		entries.sort(key=lambda item: (item[0], item[1], item[2]))
		return entries

	def ordered_string(self, cleaned_tags: List[str], character_tags: Optional[Dict] = None, series_hints: Optional[Set[str]] = None) -> str:
		return ', '.join(_display_tag(tag) for _rank, _sub, _index, tag, _group in self._entries(cleaned_tags, character_tags, series_hints))

	def grouped(self, cleaned_tags: List[str], character_tags: Optional[Dict] = None, series_hints: Optional[Set[str]] = None) -> Dict[str, List[str]]:
		groups: Dict[str, List[str]] = {}
		for _rank, _sub, _index, tag, group in self._entries(cleaned_tags, character_tags, series_hints):
			groups.setdefault(group, []).append(_display_tag(tag))
		return groups


# Global classifier instance
_classifier = TagClassifier()
_semantic = SemanticTagger()
_cleaner = TagCleaner()
_formatter = TagFormatter()


# Public API Functions
def clean_tags(tag_string: str) -> List[str]:
	"""
	Clean tags by removing question marks and numbers.
	
	Args:
		tag_string: Raw tags string with potential ? and numbers
		
	Returns:
		List of cleaned tags
	"""
	return _cleaner.clean_raw_tags(tag_string)


def clean_and_format_tags(tag_string: str) -> str:
	"""
	Clean tags and format them as a comma-separated string.
	
	Args:
		tag_string: Raw tags string with potential ? and numbers
		
	Returns:
		Comma-separated cleaned tags
	"""
	cleaned_tags = clean_tags(tag_string)
	return _cleaner.format_tags_for_display(cleaned_tags)


def categorize_tags_output(tag_string: str, character_tags: Optional[Dict] = None) -> str:
	"""
	Main function to categorize tags output for display.
	
	Args:
		tag_string: Raw tags string from the model
		character_tags: Dictionary of character tags with confidence scores
		
	Returns:
		Organized, categorized tags string
	"""
	# Clean tags first
	cleaned_tags = clean_tags(tag_string)
	
	# Get ordered string
	return _semantic.ordered_string(cleaned_tags, character_tags, _series_hints(tag_string))


def generate_tags_json(tag_string: str, character_tags: Optional[Dict] = None) -> Dict[str, List[str]]:
	"""
	Main function to generate categorized JSON.
	
	Args:
		tag_string: Raw tags string from the model
		character_tags: Dictionary of character tags with confidence scores
		
	Returns:
		JSON object with categorized tags
	"""
	# Clean tags first
	cleaned_tags = clean_tags(tag_string)
	
	# Group tags in the same readable order as the categorized string
	return _semantic.grouped(cleaned_tags, character_tags, _series_hints(tag_string))


def process_tags_for_misc(tag_string: str) -> Tuple[str, str, Dict[str, List[str]]]:
	"""
	Process tags for the Misc tab - clean and categorize them.
	
	Args:
		tag_string: Raw tags string with potential ? and numbers
		
	Returns:
		Tuple of (cleaned_tags_string, categorized_string, categorized_json)
	"""
	# Clean the tags first
	cleaned_tags_string = clean_and_format_tags(tag_string)
	
	# Then categorize the cleaned tags
	categorized_string = categorize_tags_output(tag_string)
	categorized_json = generate_tags_json(tag_string)
	
	return cleaned_tags_string, categorized_string, categorized_json


# Legacy compatibility functions
def classify_tags_for_display(tag_string: str, character_tags: Optional[Dict] = None) -> str:
	"""Legacy function - use categorize_tags_output instead."""
	return categorize_tags_output(tag_string, character_tags)


def generate_categorized_json(tag_string: str, character_tags: Optional[Dict] = None) -> Dict[str, List[str]]:
	"""Legacy function - use generate_tags_json instead."""
	return generate_tags_json(tag_string, character_tags)


"""
How to test:
python -c "
from modules.classifyTags import process_tags_for_misc, clean_tags

# Test example
test_input = 'tags here'

print('Input:', test_input)
print()

# Test cleaning
cleaned = clean_tags(test_input)
print('Cleaned tags:', cleaned)
print()

# Test full processing
cleaned_str, categorized_str, categorized_json = process_tags_for_misc(test_input)

print('Cleaned output:', cleaned_str)
print('Categorized output:', categorized_str)
print('Categorized JSON:', categorized_json)
"
"""