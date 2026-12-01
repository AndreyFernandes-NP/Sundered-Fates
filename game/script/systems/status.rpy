################################################################################
## STATUS FILE
##
## SPOILERS!! Finally, a file with actual things in it! If you want to avoid
## future unlocks and minor spoilers, close this now. Otherwise, welcome in!
##
## This is where the player's canon and hidden stats live, along with their
## defaults, limits, validation, and training hook (temporary combat stats stay
## separated). Strength covers both strength and vitality, Agility combines
## dexterity and reflexes, perception it is what it is, and it's only unlocked
## in a specific dream world later in the story, same with Magic. Also,
## Magic and Swordsmanship are the only available trainable schools to the player.
## Divine Factor is... you'll find out.
################################################################################

init -20 python:
    import math
    
    STATUS_DEFAULTS = {
        "strength": 1.0,
        "agility": 1.0,
        "perception": 1.0,
        "swordsmanship": 1.0,
        "magic": 1.0,
        "willpower": 1.0,
        "divine_factor": 0.0,
    }

    ## Yeah the status system is based off unordinary, how did you know? GO READ IT
    STATUS_LIMITS = {
        "strength": (1.0, 10.0),
        "agility": (1.0, 10.0),
        "perception": (1.0, 10.0),
        "swordsmanship": (1.0, 10.0),
        "magic": (1.0, 10.0),
        "willpower": (1.0, 10.0),
    }

    ## Locked stats can 'add' all progress, retain a fraction on unlock, or ignore all training
    ## why did I do all of this? Welp, depends on how the future of the novel goes, so, maybe useful I guess?
    STATUS_LOCKED = {
        "perception": {
            "mode": "partial",
            "initial": 2.0,
            "retention": 0.5,
        },
    }

    HIDDEN_STATS = ("willpower", "divine_factor")

    def status_number(value, field):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("[STATUS] %s should be a valid number" % field)

        try:
            value = float(value)
            
        except OverflowError:
            raise ValueError("[STATUS] how the fuck did you make '%s' overflow? This isn't dragon ball bruh" % field)

        if not math.isfinite(value):
            raise ValueError("[STATUS] %s should be finite" % field)

        return value

    def status_range(value, field):
        if isinstance(value, (tuple, list)):
            if len(value) != 2:
                raise ValueError("[STATUS] %r should contain exactly two values" % field)
            
            minimum, maximum = value
        
        else:
            minimum = maximum = value
        
        minimum = status_number(minimum, field)
        maximum = status_number(maximum, field)

        if minimum < 0 or maximum < minimum:
            raise ValueError("[STATUS] Invalid range for %s, min/max received: %r" % (field, value))
        
        return minimum, maximum

    def status_training_gain(stats, name, base_gain, *, limit, sessions=0, scale=0.1, prof_ref=1.0, decay=0.80, min_efficiency=0.2, novelty_bonus=(1.30, 1.50), rng=None, blocked=False):
        """
        Calculates how much an attribute can grow from a set training session,
        following a somewhat specific mathematical formula, just lookup one of
        the training.rpy templates to how add your own.

        This function only calculates the gain, it doesn't modify any
        attributes or training sessions by itself, so you need to call
        another function to increase each stat based on the gain returned by this.
        """
        current = stats.get(name)

        # Validate our training parameters
        limit = status_number(limit, "limit")
        scale = status_number(scale, "scale")
        prof_ref = status_number(prof_ref, "prof_ref")
        decay = status_number(decay, "decay")
        min_efficiency = status_number(min_efficiency, "min_efficiency")

        minimum, maximum = STATUS_LIMITS[name]

        if not minimum <= limit <= maximum:
            raise ValueError("[STATUS] Invalid training limit for %s, min/max received: %r" % (name, limit))

        if scale < 0:
            raise ValueError("[STATUS] scale shouldn't be negative, fix that where you call '%s'" % name)

        if prof_ref <= 0:
            raise ValueError("[STATUS] prof_ref should be greater than zero, fix that where you call '%s'" % name)

        if not 0.0 <= decay <= 1.0:
            raise ValueError("[STATUS] decay should be between 0 and 1, not %r in '%s'" % (decay, name))

        if not 0.0 <= min_efficiency <= 1.0:
            raise ValueError("[STATUS] min_efficiency should be between 0 and 1, not %r in '%s'" % (min_efficiency, name))

        if (isinstance(sessions, bool) or not isinstance(sessions, int) or sessions < 0):
            raise ValueError("[STATUS] how the hell did you trained for negative sessions? fix your code for '%r'" % name)

        b_min, b_max = status_range(base_gain, "base_gain")
        n_min, n_max = status_range(novelty_bonus, "novelty_bonus")

        # If there's nothing left to learn from this training
        headroom = max(0.0, limit - current)

        if blocked or headroom == 0.0:
            return 0.0

        if rng is None:
            rng = renpy.random

        ## 1) Base potential of this training
        base_raw = rng.uniform(b_min, b_max) * scale

        ## 2) The closer we are to mastering this training, the less useful it becomes
        prof_factor = math.tanh(headroom / prof_ref)

        ## 3) Repeating the same training reduces its efficiency, but never below our minimum
        rep_factor = (min_efficiency + (1.0 - min_efficiency) * decay ** sessions)

        ## 4) Experiencing a new training for the first time provides an additional learning bonus.
        nov_factor = 1.0

        if sessions == 0:
            nov_factor = rng.uniform(n_min, n_max)

        ## Calculate our final training gain
        gain = (base_raw * prof_factor * rep_factor * nov_factor)
        gain = status_number(gain, "training_gain")

        # A training should never lower an attribute or increase it beyond what it can actually teach
        return max(0.0, min(gain, headroom))

    def status_attribute(name):
        """
        Create a completely new attribute compatible with our get/set,
        or just read it and return if already exists.
        """

        def read(stats):
            return stats.get(name)

        def write(stats, value):
            stats.set(name, value)

        return property(read, write)

    class CharacterStatus(object):
        """Canonic attributes for every character"""

        # There's actually more than that, but I'll keep it simpler
        strength = status_attribute("strength")
        agility = status_attribute("agility")
        perception = status_attribute("perception")
        swordsmanship = status_attribute("swordsmanship")
        magic = status_attribute("magic")
        willpower = status_attribute("willpower")
        divine_factor = status_attribute("divine_factor")

        strg = strength
        agi = agility
        per = perception
        sword = swordsmanship
        mag = magic
        will = willpower
        divine = divine_factor

        def __init__(self, **values):
            self._values = dict()
            self._training_sessions = dict()

            initial = dict(STATUS_DEFAULTS)
            initial.update(values)

            for name, value in initial.items():
                self.set(name, value)

            self._ensure_lock_state()

        def _require_name(self, name):
            if not isinstance(name, str) or name not in STATUS_DEFAULTS:
                raise ValueError("[STATUS] Unknown stat: %r" % (name,))

        def get(self, name):
            """Returns an stat based on its full name"""

            self._require_name(name)
            self._ensure_lock_state()
            return self._values[name]

        def get_all(self, include_hidden=True):
            """Returns a dict COPY of all our stats"""
            self._ensure_lock_state()

            return {name: value for name, value in self._values.items() if include_hidden or name not in HIDDEN_STATS}

        def _ensure_lock_state(self):
            if all(hasattr(self, name) for name in ("_locked_attributes", "_unlocked_stats", "_locked_progress")):
                return

            self._locked_attributes = {}
            self._unlocked_stats = set(self._values)
            self._locked_progress = {}

            for name, settings in STATUS_LOCKED.items():
                self._require_name(name)

                if not isinstance(settings, dict):
                    raise TypeError("[STATUS] Lock settings for '%s' must be a dictionary" % name)

                mode = settings.get("mode")

                if mode not in ("add", "partial", "none"):
                    raise ValueError("[STATUS] Unknown lock mode for '%s', %r" % (name, mode))

                allowed = {"mode", "initial"} | ({"retention"} if mode == "partial" else set())
                unknown = set(settings) - allowed

                if unknown:
                    raise ValueError("[STATUS] Unknown lock settings for '%s', %r" % (name, sorted(unknown)))

                initial = status_number(settings.get("initial", STATUS_DEFAULTS[name]), name + " initial value")
                minimum, maximum = STATUS_LIMITS.get(name, (0.0, None))

                if initial < minimum or (maximum is not None and initial > maximum):
                    raise ValueError("[STATUS] Invalid unlock value for '%s', %r" % (name, initial))

                normalized = {"mode": mode, "initial": initial}

                if mode == "partial":
                    retention = status_number(settings.get("retention", 0.5), name + " retention")

                    if not 0.0 <= retention <= 1.0:
                        raise ValueError("[STATUS] Retention for '%s' must be between 0 and 1" % name)

                    normalized["retention"] = retention

                self._locked_attributes[name] = normalized
                self._unlocked_stats.discard(name)
                self._locked_progress[name] = 0.0
                self._values[name] = self.set(name, initial)

        def is_unlocked(self, name):
            self._require_name(name)
            self._ensure_lock_state()

            return name not in self._locked_attributes or name in self._unlocked_stats

        def get_locked_progress(self, name):
            self._require_name(name)
            self._ensure_lock_state()

            return self._locked_progress.get(name, 0.0)

        def unlock(self, name):
            self._require_name(name)
            self._ensure_lock_state()

            if name not in self._locked_attributes:
                raise ValueError("[STATUS] %s is not configured as a locked attribute" % name)

            if name in self._unlocked_stats:
                raise ValueError("[STATUS] %s is already unlocked" % name)

            settings = self._locked_attributes[name]
            if settings["mode"] == "add":
                retention = 1.0

            elif settings["mode"] == "partial":
                retention = settings["retention"]
                
            else:
                retention = 0.0

            value = settings["initial"] + self._locked_progress[name] * retention
            self._unlocked_stats.add(name)
            self._locked_progress[name] = 0.0

            return self.set(name, value)

        def set(self, name, value):
            """Sets a value to the stat being passed, clamping it to its limits if there's one"""

            self._require_name(name)
            value = status_number(value, name)
            minimum, maximum = STATUS_LIMITS.get(name, (0.0, None))

            if minimum is not None:
                value = max(minimum, value)

            if maximum is not None:
                value = min(maximum, value)

            self._values[name] = value
            return value

        def add(self, name, amount):
            """You can use this to simply add or subtract anything, but it'll only returns the difference"""

            previous = self.get(name)
            amount = status_number(amount, "amount")
            current = self.set(name, previous + amount)

            return current - previous

        def get_training_sessions(self, training_id):
            return getattr(self, "_training_sessions", {}).get(training_id, 0)

        def get_train_history(self):
            return dict(getattr(self, "_training_sessions", {}))

        def train(self, training, rng=None, *, grade=1.0):
            """
            Calculates and applies a training session to one or more stats,
            depending on which stats are trained by that session.

            Returns a dict containing the actual gain of each attribute in order
            """

            if not isinstance(training, dict):
                raise TypeError("[STATUS] Training should be a dictionary, instead got: %r" % (training,))

            self._ensure_lock_state()

            # Training performance multiplier
            grade = status_number(grade, "grade")

            if not 0.0 <= grade <= 2.0:
                raise ValueError("[STATUS] Training grade should be between 0 and 2, received: %r" % grade)

            training_id = training["id"]
            attributes = training["gains"]

            # Validate our training identifier
            if (not isinstance(training_id, str) or not training_id.strip()):
                raise ValueError("[STATUS] Training should have a valid ID, current: %r" % training_id)

            # A training session must develop at least one attribute
            if not isinstance(attributes, dict) or not attributes:
                raise ValueError("[STATUS] Training '%s' should have at least one attribute, instead it got %r" % (training_id, attributes))

            sessions = self.get_training_sessions(training_id)

            # These parameters can be shared between all attributes or individually overridden by each one of them
            shared_fields = ("scale", "prof_ref", "decay", "min_efficiency", "novelty_bonus")

            # Make sure we didn't misspell any general parameter
            for field in training:
                if field not in ("id", "gains") + shared_fields:
                    raise ValueError("[STATUS] Unknown training parameter: %r" % field)

            shared_context = {key: training[key] for key in shared_fields if key in training}
            planned_gains = dict()
            planned_locked_progress = dict()

            # Calculate everything BEFORE modifying any attribute
            for name, config in attributes.items():
                if not isinstance(name, str):
                    raise TypeError("[STATUS] Training attribute should be a string, not %r from '%s'" % (type(name), name))

                name = name.lower()
                self._require_name(name)

                if name in HIDDEN_STATS:
                    raise ValueError("[STATUS] %s can't be trained by normal means, create a special method for it instead" % name)

                if name in planned_gains:
                    raise ValueError("[STATUS] Duplicated training attribute: %r" % name)

                if not isinstance(config, dict):
                    raise TypeError("[STATUS] Invalid training config for %s" % name)


                context = dict(shared_context)
                context.update(config)

                lock_settings = self._locked_attributes.get(name)
                is_locked = lock_settings is not None and name not in self._unlocked_stats

                training_stats = self.get_all()

                if is_locked:
                    training_stats[name] = lock_settings["initial"] + self._locked_progress[name]

                blocked = is_locked and lock_settings["mode"] == "none"
                gain = status_training_gain(training_stats, name, sessions=sessions, rng=rng, blocked=blocked, **context)
                gain = status_number(gain, "training_gain")

                if gain < 0:
                    raise ValueError("[STATUS] Huh? Training function shouldn't return a negative gain, happened on '%r'" % name)

                if blocked:
                    planned_gains[name] = 0.0
                    continue

                headroom = max(0.0, context["limit"] - training_stats[name])
                gain = min(gain * grade, headroom)

                if is_locked:
                    planned_gains[name] = 0.0
                    planned_locked_progress[name] = gain
                else:
                    planned_gains[name] = gain

            # Now that everything has been calculated and validated, we can finally apply our gains
            actual_gains = dict()

            for name, gain in planned_gains.items():
                actual_gains[name] = self.add(name, gain)

            for name, gain in planned_locked_progress.items():
                self._locked_progress[name] += gain

            # Count only ONE session, regardless of how many attributes were developed during this training
            if any(gain > 0.0 for gain in actual_gains.values()) or any(gain > 0.0 for gain in planned_locked_progress.values()):

                if not hasattr(self, "_training_sessions"):
                    self._training_sessions = dict()

                self._training_sessions[training_id] = sessions + 1

            return actual_gains

default player_status = CharacterStatus(strength=2.0, agility=2.0, swordsmanship=2.0, divine_factor=5.0)
default plr = player_status
