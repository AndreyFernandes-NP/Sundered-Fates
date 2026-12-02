init -10 python:

    def qte_visual_transform(name):
        if name is None:
            return None

        qte_require(isinstance(name, str) and name.isidentifier(), "Expected a named Ren'Py transform, '%r' is invalid" % name)
        value = getattr(renpy.store, name, None)

        if value is None and name == "Center":
            value = getattr(renpy.store, "truecenter", None)

        qte_require(isinstance(value, Transform), "Unknown transform: " + name)

        return value

    def qte_visual_transition(name):
        if name is None:
            return None

        qte_require(isinstance(name, str) and name.isidentifier(), "Expected a valid named transition, '%r' is invalid" % name)

        value = getattr(renpy.store, name, None)
        qte_require(callable(value), "Unknown transition: " + name)

        return value

    def qte_visual_properties(value):
        qte_require(isinstance(value, builtins.dict), "set_property requires an object at least")

        reserved = {"child", "function", "style", "focus", "default", "reset"}
        qte_require(all(isinstance(k, str) and not k.startswith("_") and k not in reserved for k in value), "Invalid transform property name")

        try:
            Transform(**value)
        except Exception as exc:
            raise ValueError("[QTE VISUAL] Invalid transform properties: " + repr(value)) from exc

        for key in ("xpos", "ypos"):
            if key in value:
                qte_require(value[key] is None or qte_number(value[key]), key + " must be a number or None")

        return dict(value)

    def qte_visual_merge_properties(current, changes):
        result = dict(current)

        for key, value in changes.items():
            result.pop(key, None)
            result[key] = value

        return result

    class QTEVisualClock:
        
        def __init__(self):
            self.time = 0.0

    class QTEVisualTimed(renpy.Displayable):
        """Uses elapsed time from a shared visual clock relative to this wrapper's origin."""

        def __init__(self, child, clock, origin=0.0, local=False, anchor=None):
            super().__init__()
            self.child = child
            self.clock = clock
            self.origin = origin
            self.local = local
            self.anchor = anchor

        def visit(self):
            return [self.child]

        def get_placement(self):
            if self.local:
                return (0, 0, 0, 0, 0, 0, False)
            return self.child.get_placement()

        def render(self, width, height, st, at):
            elapsed = max(0.0, self.clock.time - self.origin)
            child = renpy.render(self.child, width, height, elapsed, elapsed)

            if self.local:
                result = renpy.Render(width, height)
                xanchor, yanchor = self.anchor or (0, 0)
                child_width, child_height = child.get_size()
                position = renpy.display.displayable.place(width, height, child_width, child_height, (xanchor, yanchor, xanchor, yanchor, 0, 0, False))
                result.blit(child, position)

                return result

            return child

    def qte_visual_alpha_transition(displayable):
        """Enable alpha on transition displayables that expose it, including any nested transitions"""
        if isinstance(displayable, renpy.display.transition.Transition):
            if hasattr(displayable, "alpha"):
                displayable.alpha = True

            for child in getattr(displayable, "transitions", ()):
                qte_visual_alpha_transition(child)

    class QTEVisualView(renpy.Displayable):
        """Manage a displayable target and any transition currently running between targets"""

        def __init__(self, clock):
            super().__init__()
            self.clock = clock
            self.target = None
            self.previous = None
            self.placement = Null()
            self.effect = None
            self.effect_at = 0.0
            self.effect_duration = 0.0

        @property
        def drawing(self):
            return self.target is not None or self.effect is not None

        def change(self, target, transition=None):
            """Set a new target and optionally transition from the current target"""
            # Start interruptions from the last target instead of nesting unfinished transitions
            previous = self.target
            effect = None

            if transition is not None and (previous is not None or target is not None):
                reference = target or previous
                _, _, xanchor, yanchor, _, _, _ = reference.get_placement()
                anchor = (xanchor, yanchor)
                old = QTEVisualTimed(previous or Null(), self.clock, local=True, anchor=anchor)
                new = QTEVisualTimed(target or Null(), self.clock, local=True, anchor=anchor)

                try:
                    effect = transition(old_widget=old, new_widget=new)

                except Exception as exc:
                    raise ValueError("[QTE DISPLAYABLE] This transition cannot be applied to one displayable. Use a displayable transition, or ATL for movement") from exc

                effect = renpy.displayable(effect)
                duration = getattr(effect, "delay", None)

                qte_require(qte_number(duration) and duration >= 0, "Visual transition needs a finite delay, instead got: %r" % duration)
                qte_visual_alpha_transition(effect)

                if duration == 0:
                    effect = None

            self.previous = previous if effect is not None else None

            self.target = target
            self.placement = target or previous or self.placement

            self.effect = effect
            self.effect_at = self.clock.time
            self.effect_duration = 0.0 if effect is None else duration

            renpy.redraw(self, 0)

        def update(self):
            if self.effect is not None and self.clock.time - self.effect_at >= self.effect_duration:
                self.effect = None
                self.previous = None

                renpy.redraw(self, 0)
                return True

            return False

        def visit(self):
            return [d for d in (self.target, self.previous, self.effect) if d is not None]

        def per_interact(self):
            renpy.redraw(self, 0)

        def get_placement(self):
            return self.placement.get_placement()

        def render(self, width, height, st, at):
            if self.effect is None:
                if self.target is None:
                    return renpy.Render(0, 0)

                return renpy.render(self.target, width, height, self.clock.time, self.clock.time)

            # Size the transition canvas to the image states so Fade's Solid doesn't cover the entire screen
            sizes = [renpy.render(d, width, height, self.clock.time, self.clock.time).get_size() for d in (self.previous, self.target) if d is not None]

            w = max(1, int(math.ceil(max(size[0] for size in sizes))))
            h = max(1, int(math.ceil(max(size[1] for size in sizes))))

            elapsed = self.clock.time - self.effect_at
            canvas = Fixed(self.effect, xysize=(w, h))
            
            return renpy.render(canvas, w, h, elapsed, elapsed)
