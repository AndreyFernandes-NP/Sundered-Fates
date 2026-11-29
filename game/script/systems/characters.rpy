################################################################################
## CHARACTERS FILE
##
## No spoilers here! Heh- gotcha, thought it would have little fun facts
## about any major character? Nuh uh, this file's only about defines and their
## setup + how they're registered in the game. Technical stuff, to be exactly.
## But in any case, if you take character names as spoilers, then beware!
################################################################################


## ch_db is a dictionary holding all registered character objects.
## and registered_characters... I genuinely forgot its use rn, but gonna let it stay anyway.
default ch_db = {}
default registered_characters = []

## We initialize a list of character data, then loop through to create charRegister instances.
init python:
    from dataclasses import dataclass

    @dataclass
    class charRegister:
        char_id:    str
        power:      int     # It's the average power of that character, be magical or physical
        agi:        int     # How fast they are, more noticeable during combat through QTEs
        vit:        int     # If you can actually hit and do damage, how much in average they can resist before dying/passing out

    ## Just a little more info, each stat can and WILL be used for different things and scenarios, this is just to get a simple
    ## grasp of how they function mainly in combat scenes, if a character is recorrent, important, or powerful, they WILL have
    ## a custom CharacterStatus definition from them specifically at their script, so mostly of these are only used during QTEs.
    ## Each character gets stats like Power, Agility and Vitality, while canonically they would have the same as the player.
    characters = [
        {"id": "testing_dummy", "power": 1, "agi": 1, "vit": 1},
        {"id": "average_dummy", "power": 3, "agi": 3, "vit": 3},
        {"id": "strong_dummy", "power": 6, "agi": 6, "vit": 6},
        {"id": "nerfed_cb", "power": 2, "agi": 2, "vit": 2},
        {"id": "cb", "power": 6, "agi": 9, "vit": 69},
        {"id": "sel", "power": 1, "agi": 1, "vit": 1}
    ]

    def register_characters():
        for data in characters:
            char_id = data["id"]

            if char_id not in ch_db:
                ch_db[char_id] = charRegister(
                    char_id=char_id,
                    power=data["power"],
                    agi=data["agi"],
                    vit=data["vit"]
                )
    
        # if "cb" in ch_db: pass # if example for function
    
    def register_character(char_id, power=1, agi=1, vit=1):
        if char_id not in ch_db:
            ch_db[char_id] = charRegister(
                char_id=char_id,
                power=power,
                agi=agi,
                vit=vit
            )

### ALL CHARACTERS CURRENTLY IN THE GAME
## - Prologue
default mc = "" # Move this to another place later
define m = Character("[mc]", color = '#ff9e00')
define unk = Character(_("Unknown"), color="#777777")
define stranger = Character("???", color="#666666")
define cb = Character(_("Cumbeard"), color="#ffffff")
define sel = Character("Seleris", color="#5b3475")


## - Starting Village


## - Dream Realms