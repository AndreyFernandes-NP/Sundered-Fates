init -5 python:
    QTE_SKINS = {
        "default": {
            "idle": "images/testing/ui/qte_test.png",
            "hover": None,
            "approach": "images/testing/ui/zoom_circle.png",
            "scale": 1.0,
            "base_size": 256,
        },

        "small_d": {
            "scale": 0.5,
        }
    }

    def qte_skin(name="default", overrides=None):
        """Copies a preset and applies any local overrides to the button skin"""

        qte_require(isinstance(name, str) and name in QTE_SKINS, "Unknown QTE skin: " + repr(name))

        if overrides is None:
            overrides = {}

        qte_require(isinstance(overrides, builtins.dict), "Visual override must be an object, instead got %r" % (overrides,))
        skin = dict(QTE_SKINS["default"])
        skin.update(QTE_SKINS[name])
        skin.update(overrides)

        allowed = {
            "idle",
            "hover",
            "approach",
            "scale",
            "base_size",
        }

        qte_require(set(skin) <= allowed, "There are unknown fields present in QTE skin, got: %r" % skin)
        qte_require(isinstance(skin["idle"], str) and bool(skin["idle"].strip()), "A skin needs at least an idle image")

        for key in ("hover", "approach"):
            value = skin[key]

            qte_require(value is None or (isinstance(value, str) and bool(value.strip())), key + " must be an image name/path or None")
        
        scale = skin["scale"]

        qte_require(qte_number(scale) and scale > 0, "Skin scale must be a positive number")

        if skin["approach"] is not None:
            qte_require(scale * 0.75 > 0.01, "Approach scale is too small for the approaching formula, must be bigger than 0.1")
        
        qte_require(type(skin["base_size"]) is int and skin["base_size"] > 0, "Skin base_size must be a positive integer")

        if skin["hover"] is None:
            skin["hover"] = skin["idle"]
        
        return skin
    
    class QTEButtonView(renpy.Displayable):
        def __init__(self, child):
            super().__init__()
            self.child = child

        def visit(self):
            return [self.child]

        def get_placement(self):
            return self.child.get_placement()

        def render(self, width, height, st, at):
            return renpy.render(self.child, width, height, st, at)

        def set_child(self, child):
            self.child = child
            renpy.redraw(self, 0)

    class QTEButtonImage(renpy.Displayable):
        def __init__(self, idle, hover):
            super().__init__()
            self.idle = idle
            self.hover = hover
            self.is_hovered = False

        def visit(self):
            return [self.idle, self.hover]

        def get_placement(self):
            child = self.hover if self.is_hovered else self.idle
            return child.get_placement()

        def render(self, width, height, st, at):
            child = self.hover if self.is_hovered else self.idle
            return renpy.render(child, width, height, st, at)

        def set_hovered(self, is_hovered):
            if self.is_hovered != is_hovered:
                self.is_hovered = is_hovered
                renpy.redraw(self, 0)

    class QTEButtonVisual:
        """Display an interaction button with specific skin values"""

        def __init__(self, interaction):
            self.interaction = interaction
            definition = interaction.definition

            self.skin = qte_skin(definition.get("skin", "default"), definition.get("visual"))
            self.scale = float(self.skin["scale"])
            self.box_size = max(1, int(self.skin["base_size"] * self.scale * 3))
            duration = interaction.duration

            self.button_fade = min(max(0.2, duration / 10.0), 0.5)
            self.approach_fade = min(0.2 + (duration / 10.0), 0.5)

            self.approach_start = self.scale * 3.0
            self.approach_end = self.scale * 0.75
            self.approach_duration = None

            if self.skin["approach"] is not None:
                self.approach_duration = (duration * (self.approach_start - self.approach_end) / (self.approach_start - 0.01))

            self.clock = QTEVisualClock()
            self.image = QTEButtonImage(renpy.displayable(self.skin["idle"]), renpy.displayable(self.skin["hover"]))
            self.base = Transform(child=self.image, function=self.animate_button, xzoom=-1 if definition.get("mirrored", False) else 1, subpixel=True)

            self.view = QTEButtonView(self.base)

        def update(self, dt):
            self.clock.time += dt

        def set_hovered(self, is_hovered):
            self.image.set_hovered(is_hovered)

        def animate_button(self, trans, st, at):
            elapsed = max(0.0, self.interaction.visual_elapsed)

            trans.zoom = self.scale
            trans.alpha = min(1.0, elapsed / self.button_fade)

            return 0.0 if elapsed < self.button_fade else None

        def animate_approach(self, trans, st, at):
            elapsed = max(0.0, self.interaction.visual_elapsed)
            duration = self.approach_duration

            if duration is None:
                trans.alpha = 0.0
                return None

            progress = min(1.0, elapsed / duration)
            trans.zoom = self.approach_start + (self.approach_end - self.approach_start) * progress

            if elapsed >= duration:
                trans.alpha = 0.0
                return None
            
            trans.alpha = min(1.0, elapsed / self.approach_fade)

            return 0.0

        def _event_transform(self, name, event, result=None, child=None):
            factory = qte_visual_transform(name)
            parameters = getattr(factory, "parameters", None)
            available = {
                "success": None if result is None else result["success"],
                "reason": event if result is None else result["reason"],
                "result": result,
            }

            if result is not None:
                available.update(result)

            names = set() if parameters is None else set(parameters.parameters)
            arguments = {key: value for key, value in available.items() if key in names}

            transform = factory(child=self.base if child is None else child, **arguments)
            transform.set_transform_event("show")

            return transform

        def play(self, name, event, effects=None):
            result = self.interaction.result if event == "end" else None
            if event == "end":
                child = Transform(
                    child=renpy.displayable(self.skin["idle"]),
                    zoom=self.scale,
                    alpha=1.0,
                    xzoom=-1 if self.interaction.definition.get("mirrored", False) else 1,
                    subpixel=True,
                )
                transform = self._event_transform(name, event, result, child)
                effects.add(transform, self.interaction.definition["x"], self.interaction.definition["y"])
                return

            transform = self._event_transform(name, event, child=self.base)
            self.view.set_child(QTEVisualTimed(transform, self.clock, self.clock.time))

            self.interaction.invalidate_view()

    class QTEButtonEffects:
        """Draw non-interactive button end animations until their ATL finishes."""

        def __init__(self):
            self.items = []
            self.revision = 0
            self.serial = 0
            self.clock = QTEVisualClock()

        def add(self, displayable, x, y):
            self.serial += 1
            view = QTEVisualTimed(displayable, self.clock, self.clock.time)
            self.items.append({
                "displayable": displayable,
                "view": view,
                "x": x,
                "y": y,
                "serial": self.serial,
            })

            self.revision += 1
            renpy.redraw(view, 0)

        def update(self, dt):
            self.clock.time += dt
            items = [item for item in self.items if not item["displayable"].done]

            if len(items) != len(self.items):
                self.items = items
                self.revision += 1

        def clear(self):
            if self.items:
                self.items.clear()
                self.revision += 1
