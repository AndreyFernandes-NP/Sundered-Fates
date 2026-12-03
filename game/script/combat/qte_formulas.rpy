init -25 python:
    import math
    from collections.abc import Mapping

    ## What does each means?
    ## IN ORDER: k_up, k_down, t_min, t_max
    ## K_up is basically how much the duration will increase in favor of the player,
    ## while k_down is literally the opposite.
    ## T_min means time_min or minimal_time, it can't go below that value, same goes with t_max, can't go above
    QTE_FORMULA_DURATION_RULES = {
        "easy": (0.35, 0.25, 1.0, 7.0),
        "medium": (0.30, 0.35, 0.5, 5.0),
        "hard": (0.25, 0.50, 0.4, 3.0),
        "extreme": (0.20, 0.60, 0.3, 2.0),
        "impossible": (0.0, 0.70, 0.1, 1.0),
    }

    ## What does each means?
    ## Again, in order: k_coefficient and s_max
    ## K is just a constant that can pump the scale up and down depending on its value,
    ## if you want the button scale reduction to be higher just increase it, otherwise it's just the opposite
    ## s_max is the same as max_scale in %, it's a way to control how much we want the reduction to be capped off
    QTE_FORMULA_SCALE_RULES = {
        "easy": (0.0, 0.0),
        "medium": (0.10, 0.15),
        "hard": (0.17, 0.15),
        "extreme": (0.20, 0.25),
        "impossible": (0.0, 0.0),
    }

    ## Most of the names are self-explanatory, but explaining it anyways-
    ## passive_k and passive_p are constants for the passive bonus formula, which is always applied if the player has perception
    ## extra_k and extra_p are constants for the extra bonus formula, where it's only applied if the player has perception and
    ## his agility is higher than the opponent's, otherwise just the passive is applied.
    ## Each cap is the limit for its respective bonus, total_cap being the only and one supreme limit for both combined
    ## adv_rate is the constant for the agility advantage factor, which is used to calculate the extra bonus, you can pump
    ## each of these values to make the perception bonus either stronger or weaker, it's up to you
    QTE_FORMULA_PERCEPTION = {
        "passive_k": 0.015,
        "passive_p": 1.2,
        "extra_k": 0.005,
        "extra_p": 1.5,
        "passive_cap": 0.15,
        "total_cap": 0.3,
        "adv_rate": 0.9,
    }

    def qte_formula_difficulty(value):
        """
        Turn the difficulty we got into a name the formulas can use,
        if we receive a None then it means the QTE is not using any
        """
        if value is None:
            return None

        aliases = {
            "easy": "easy",
            "medium": "medium", "normal": "medium",
            "hard": "hard",
            "extreme": "extreme",
            "impossible": "impossible",
        }

        if not isinstance(value, str) or value.strip().lower() not in aliases:
            raise ValueError("[QTE FORMULA] Unknown difficulty '%r', typo maybe?" % (value,))

        return aliases[value.strip().lower()]

    def qte_formula_validate_number(value, name, positive=False):
        """Make sure this value won't break the formula, positive=True rejects zero or less"""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("[QTE FORMULA] %s must be a number" % name)

        try:
            number = float(value)

        except OverflowError:
            raise ValueError("[QTE FORMULA] %s exceeds the supported numeric range, check it in qte_formulas.rpy" % name)

        if not math.isfinite(number) or (positive and number <= 0):
            requirement = "finite and positive" if positive else "finite"
            raise ValueError("[QTE FORMULA] %s must be %s" % (name, requirement))

        return number

    def qte_formula_read_agility(stats):
        """
        Read Agility from a dict or object, accepts "agi" because it's shorter
        if both dict keys exist, the full "agility" name is choosen instead
        """
        if stats is None:
            return None

        if isinstance(stats, Mapping):
            return stats.get("agility") if "agility" in stats else stats.get("agi")

        return getattr(stats, "agility", getattr(stats, "agi", None))

    def qte_formula_read_perception(stats):
        """
        Read Perception from a dict or object, accepts "per" because it's shorter,
        if both dict keys exist, the full "perception" name is choosen instead
        """
        if stats is None:
            return None

        if isinstance(stats, Mapping):
            return stats.get("perception") if "perception" in stats else stats.get("per")

        return getattr(stats, "perception", getattr(stats, "per", None))

    def qte_formula_context(player_stats, opponent_stats, difficulty):
        """
        Get both Agility values and the difficulty ready for the formulas,
        if the difficulty or either Agility is missing, skip it and don't apply anything
        """
        if difficulty is None or player_stats is None or opponent_stats is None:
            return None

        player = qte_formula_read_agility(player_stats)
        opponent = qte_formula_read_agility(opponent_stats)

        if player is None or opponent is None:
            return None

        return (
            qte_formula_validate_number(player, "Player agility"),
            qte_formula_validate_number(opponent, "Opponent agility"),
            qte_formula_difficulty(difficulty),
        )

    def qte_formula_adjust_duration(base, player_stats=None, opponent_stats=None, difficulty=None):
        """
        Use the Agility gap to change how long is the duration from this QTE that the player gets

        Difficulty sets how strong the change is and its min/max, 
        if there's no usable comparison, keep the base duration
        """
        context = qte_formula_context(player_stats, opponent_stats, difficulty)

        if context is None:
            return base

        player, opponent, difficulty = context

        value = qte_formula_validate_number(base, "Base duration", positive=True)
        up, down, minimum, maximum = QTE_FORMULA_DURATION_RULES[difficulty]

        difference = player - opponent
        coefficient = up if difference >= 0 else down

        # This is base * exp(coefficient * agility gap), without multiplying first
        log_duration = math.log(value) + coefficient * difference

        if log_duration <= math.log(minimum):
            return minimum

        if log_duration >= math.log(maximum):
            return maximum

        if difference == 0:
            return base

        return math.exp(log_duration)

    def qte_formula_adjust_scale(base, player_stats=None, opponent_stats=None, difficulty=None, player_status=None):
        """
        Make the button smaller when the opponent has higher Agility than the player,
        if it's the opposite then apply a bonus from the player's Perception attribute, if it's unlocked
        """
        context = qte_formula_context(player_stats, opponent_stats, difficulty)

        if context is None:
            return base

        player, opponent, difficulty = context
        perception = qte_formula_read_perception(player_stats)
        value = qte_formula_validate_number(base, "Base scale", positive=True)

        coefficient, cap = QTE_FORMULA_SCALE_RULES[difficulty]
        disadvantage = max(0.0, opponent - player)

        reduction = 0.0
        if cap > 0 and disadvantage > 0:
            # expm1 keeps tiny reductions accurate when the Agility gap is small
            reduction = min(cap, -math.expm1(-coefficient * disadvantage))

        perception_bonus = qte_formula_perception_bonus(perception, player, opponent, player_status=player_status)
        return value * (1.0 - reduction + perception_bonus)

    def qte_formula_perception_bonus(perception, player_agility, opponent_agility, player_status=None):
        """Compute both passive and extra bonuses from perception attribute"""

        if perception is None:
            return 0.0

        is_unlocked = getattr(player_status, "is_unlocked", None)
        if callable(is_unlocked) and not is_unlocked("perception"):
            return 0.0

        formula = QTE_FORMULA_PERCEPTION

        per = qte_formula_validate_number(perception, "Perception")
        per = max(0.0, per)

        if per == 0:
            return 0.0

        plr_agi = qte_formula_validate_number(player_agility, "Player agility", positive=True)
        opp_agi = qte_formula_validate_number(opponent_agility, "Opponent agility", positive=True)

        for name in ("passive_k", "extra_k", "adv_rate"):
            if qte_formula_validate_number(formula[name], name) <= 0:
                raise ValueError("[QTE FORMULA] '%s' must be a positive number, got %r" % (name, formula[name]))

        for name in ("passive_p", "extra_p"):
            qte_formula_validate_number(formula[name], name, positive=True)

        # 1) Calculates the passive bonus from perception capped at passive_cap
        passive_raw = (formula["passive_k"] * per ** formula["passive_p"])
        passive = min(passive_raw, formula["passive_cap"])

        # 2) Gets the agility advantage and if it's zero then we don't need to calculate the extra bonus
        adv = max(0.0, plr_agi - opp_agi)

        if adv == 0:
            return passive

        # 3) Calculates the extra bonus from perception and agility advantage, capped at total_cap
        adv_factor = -math.expm1(-formula["adv_rate"] * adv)
        extra = formula["extra_k"] * per ** formula["extra_p"] * adv_factor

        return min(passive + extra, formula["total_cap"])

    def qte_formula_get_opponent(definition):
        """
        Figure out who the player is facing during this QTE,
        Use "opponent" if it's set, otherwise work it out from source/target

        If there's no matchup then we just return with None
        """
        explicit = definition.get("opponent")

        if explicit is not None:
            if not isinstance(explicit, str) or not explicit or explicit == "player":
                raise ValueError("[QTE FORMULA] opponent must identify another actor in the scene")

            return explicit

        source, target = definition.get("source"), definition.get("target")

        if source == "player" and target not in (None, "player"):
            return target

        if target == "player" and source not in (None, "player"):
            return source

        return None

    def qte_validate_difficulty(definition, session):
        """Check the difficulty and make sure an explicit opponent is in this session"""
        qte_formula_difficulty(definition.get("difficulty", getattr(session, "difficulty", None)))

        opponent = definition.get("opponent")

        if opponent is not None:
            session.actor(qte_formula_get_opponent(definition))

    def qte_formula_apply_balance(definition, session):
        """
        Copy this QTE definition and apply its Agility-based adjustments
        Durations, timeouts, and visual scales can all be adjusted, including
        per-button overrides
        """
        difficulty = definition.get("difficulty", getattr(session, "difficulty", None))

        if difficulty is None:
            return definition

        opponent_id = qte_formula_get_opponent(definition)

        if opponent_id is None:
            return definition

        player = session.actors.get("player")
        opponent = session.actors.get(opponent_id)

        player_stats = getattr(player, "stats", None)
        opponent_stats = getattr(opponent, "stats", None)
        player_status = getattr(session, "player_status", None)

        context = qte_formula_context(player_stats, opponent_stats, difficulty)

        if context is None:
            return definition

        effective = dict(definition)
        effective["duration"] = qte_formula_adjust_duration(definition.get("duration", 2.0), player_stats, opponent_stats, difficulty)

        if "timeout" in definition:
            effective["timeout"] = qte_formula_adjust_duration(definition["timeout"], player_stats, opponent_stats, difficulty)
            
        base_visual = dict(definition.get("visual") or {})
        base_skin_name = definition.get("skin", "default")
        base_skin = qte_skin(base_skin_name, base_visual)

        effective["visual"] = dict(base_visual)
        effective["visual"]["scale"] = qte_formula_adjust_scale(base_skin["scale"], player_stats, opponent_stats, difficulty, player_status)

        if "buttons" in definition:
            effective["buttons"] = []

            for original in definition["buttons"]:
                button = dict(original)

                for field in ("duration", "timeout"):
                    if field in original:
                        button[field] = qte_formula_adjust_duration(original[field], player_stats, opponent_stats, difficulty)

                # Start with the unmodified visual, otherwise using the effective one would shrink it twice
                local_visual = dict(base_visual)
                local_visual.update(original.get("visual") or {})
                local_skin = qte_skin(original.get("skin", base_skin_name), local_visual)

                button["visual"] = dict(original.get("visual") or {})
                button["visual"]["scale"] = qte_formula_adjust_scale(local_skin["scale"], player_stats, opponent_stats, difficulty, player_status)

                effective["buttons"].append(button)

        # Check the adjusted values too, then let the pattern run its usual validation
        qte_validate_pattern(effective, session)
        return effective
