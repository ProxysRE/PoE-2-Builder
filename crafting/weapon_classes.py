"""Registry for weapon/offhand catalog packs."""
PACK_GROUPS=(
    {'one_hand_swords':'One Hand Sword','two_hand_swords':'Two Hand Sword','daggers':'Dagger','claws':'Claw','flails':'Flail'},
    {'one_hand_axes':'One Hand Axe','two_hand_axes':'Two Hand Axe','one_hand_maces':'One Hand Mace','two_hand_maces':'Two Hand Mace','spears':'Spear'},
    {'bows':'Bow','crossbows':'Crossbow','quarterstaves':'Warstaff','talismans':'Talisman','quivers':'Quiver','traps':'TrapTool'},
    {'wands':'Wand','staves':'Staff','sceptres':'Sceptre','foci':'Focus'},
    {'bucklers':'Buckler','crest_shields':'CrestShield','tower_shields':'TowerShield','targes':'Targe'},
)
PACK_INDEX={name:i for i,group in enumerate(PACK_GROUPS) for name in group}
OFFHAND_CLASSES={'bucklers','crest_shields','tower_shields','targes','foci'}
CASTER_CLASSES={'wands','staves','sceptres'}
MARTIAL_CLASSES=set(PACK_INDEX)-OFFHAND_CLASSES-CASTER_CLASSES-{'quivers'}
WEAPON_CLASSES=MARTIAL_CLASSES|CASTER_CLASSES
