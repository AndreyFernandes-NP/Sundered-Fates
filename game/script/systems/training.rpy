################################################################################
## TRAINING FILE
##
## Welcome to our training file! It stores every configuration related to EVERY
## training session you could ever have, and besides their ID, mostly is not
## spoilery... though, it can still hint where you can find some specific trainings
## or even characters that you didn't knew were trainers. Be mindful of that!
##
## Each training session can develop multiple attributes at once, with their own 
## potential and some other things on top, if you're looking to add your own type
## of training session, just make a copy of the templates below and put it anywhere
## on any of your mod's files. It only takes the 5 main stats of the player as trainable.
################################################################################

init -5 python:
    TRAINING_SESSIONS = {}
    train_db = {}

    def add_training(training: dict):
        if not isinstance(training, dict):
            print("[TRAINING] Invalid training format: %r" % (training,))
            return

        training_id = training.get("id")

        if not isinstance(training_id, str) or not training_id.strip():
            print("[TRAINING] Invalid training ID '%r', should be a valid string" % training_id)
            return

        if training_id in TRAINING_SESSIONS:
            print("[TRAINING] There's already a training session with '%s' id, can't add duplicates" % training_id)
            return

        TRAINING_SESSIONS[training_id] = training
    
    def get_training(training_id):
        training = TRAINING_SESSIONS.get(training_id)

        if training is None:
            print("[WARN] Couldn't find training session '%r', did you misspell anything?" % training_id)

        return training or {}

init -4 python:
    train_templates = {
        "TEMPLATE_SIMPLE_TRAINING": {
            "id": "template_simple",
            "decay": 0.8,
            "novelty_bonus": 1.5,
            "prof_ref": 1.0,
            "scale": 0.1,

            "gains": {
                "strength": {
                    "base_gain": 3.0,
                    "limit": 4.0,
                    "min_efficiency": 0.3,
                }
            }
        },

        "TEMPLATE_MULTIPLE_ATTRIBUTES": {
            "id": "template_mult_att",
            "decay": 0.8,
            "novelty_bonus": 1.3,
            "prof_ref": 1.0,
            "scale": 0.1,

            "gains": {
                "strength": {
                    "base_gain": 5.0,
                    "limit": 2.0,
                    "min_efficiency": 0.2,
                },

                "agility": {
                    "base_gain": 2.0,
                    "limit": 1.5,
                    "min_efficiency": 0.4,
                }
            }
        }
    }
    
    train_db.update(train_templates)

# To add your own training session to the train_db, just set up a init -1 python with an uppdate to train_db and it should work fine
init 0 python:
    for training_session in train_db.values():
        if isinstance(training_session, dict):
            add_training(training_session)
        
        else:
            print("[TRAINING] It wasn't possible to add '%r' as a valid training session, check it's format and try again" % (training_session,))
            continue
