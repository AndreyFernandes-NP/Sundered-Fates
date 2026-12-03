init -20 python:

    def qte_text(name="qte_text_displayable", text="", **options):
        qte_require(not ({"op", "name", "text"} & set(options)), "Reserved qte_text option")
        qte_require(isinstance(name, str) and bool(name.strip()), "Text ID must be a non-empty string")

        return dict(options, op="text", name=name.strip(), text=text)

init -10 python:

    QTE_TEXT_OPTIONS = {
        "op", "name", "text", "at", "atl", "trans",
        "xpos", "ypos", "zorder", "action",
        "font", "size", "color", "reveal", "cps",
    }

    def qte_text_actions(value):
        if value is None:
            return ["show"]

        if isinstance(value, str):
            value = [value]

        qte_require(isinstance(value, (builtins.list, tuple)), "Text action must be an action or a list")
        actions = []

        for action in value:
            qte_require(isinstance(action, str), "Text action names must be strings")
            name = action.strip().lower()
            qte_require(name in ("show", "hide", "remove"), "Unknown text action: " + action)
            actions.append(name)

        return actions

    class QTETextRevealCallback:

        def __init__(self, item, generation):
            self.item = item
            self.generation = generation

        def __call__(self):
            if self.item.reveal_generation == self.generation:
                self.item._finish_reveal()

    class QTETextItem:
        """Keep one text's displayable, reveal progress, ATL, and transition state"""

        def __init__(self, name, serial):
            self.name = name
            self.serial = serial
            self.clock = QTEVisualClock()
            self.source = None
            self.at_key = None
            self.at_view = None
            self.atl_key = None
            self.atl_view = None
            self.config = None
            self.view = QTEVisualView(self.clock)
            self.reveal_done = True
            self.reveal_generation = 0

        def _finish_reveal(self):
            self.reveal_done = True
            renpy.redraw(self.view, 0)

        def configure(self, config, transition, restart_atl=False):
            old_config = self.config
            text_changed = old_config is None or any(config[key] != old_config[key] for key in ("text", "font", "size", "color", "reveal", "cps"))

            if text_changed:
                self.reveal_generation += 1
                self.reveal_done = not config["reveal"]
                text_kwargs = {}

                for key in ("font", "size", "color"):
                    if config[key] is not None:
                        text_kwargs[key] = config[key]

                # True uses Ren'Py's text-speed preference, just know that inline cps tags are still going to apply
                text_kwargs["slow_cps"] = True if config["cps"] is None else config["cps"]

                if config["reveal"]:
                    text_kwargs["slow_done"] = QTETextRevealCallback(self, self.reveal_generation)

                text_displayable = Text(config["text"], slow=config["reveal"], **text_kwargs)
                self.source = QTEVisualTimed(text_displayable, self.clock, self.clock.time)

            props = config["properties"]
            explicit_position = all(props.get(key) is not None for key in ("xpos", "ypos"))

            at_key = None if explicit_position else config["at"]
            at_changed = old_config is None or at_key != self.at_key
            at_view = self.at_view

            if text_changed or at_changed:
                factory = qte_visual_transform(at_key)

                if factory is None:
                    at_view = self.source

                else:
                    transform = factory(child=self.source)
                    transform.set_transform_event("show")
                    at_view = QTEVisualTimed(transform, self.clock, self.clock.time)

            atl_key = config["atl"]
            atl_view = self.atl_view

            if atl_key is None:
                atl_view = None

            elif text_changed or at_changed or restart_atl or atl_key != self.atl_key:
                transform = qte_visual_transform(atl_key)(child=at_view)
                origin = self.clock.time

                if not restart_atl and atl_key == self.atl_key and self.atl_view is not None:
                    # Preserve the running ATL timeline when replacing its text child
                    transform.take_state(self.atl_view.child)
                    transform.take_execution_state(self.atl_view.child)
                    
                    origin = self.atl_view.origin
                else:
                    transform.set_transform_event("show")

                atl_view = QTEVisualTimed(transform, self.clock, origin)

            outer = {"anchor": (0.5, 0.5)} if explicit_position else {}
            outer.update(props)
            body = Transform(child=atl_view or at_view, **outer)

            self.view.change(body if config["visible"] else None, transition)
            self.at_key, self.at_view = at_key, at_view
            self.atl_key, self.atl_view = atl_key, atl_view
            self.config = config

        def update(self, dt):
            if not self.view.drawing:
                return False

            self.clock.time += dt
            finished = self.view.update()
            animated = self.reveal_active or self.atl_key is not None or self.at_key not in QTE_IMAGE_AT

            if dt > 0 and (animated or self.view.effect is not None):
                renpy.redraw(self.view, 0)

            return finished

        @property
        def reveal_active(self):
            return self.config["reveal"] and not self.reveal_done

    class QTETexts:
        """Manage the named text objects and draw order for one QTE session"""

        def __init__(self, qte_manager):
            self.qte_manager = qte_manager
            self.items = {}
            self.outgoing = []
            self.serial = 0
            self.revision = 0

        def validate(self, step):
            qte_require({"op", "name", "text"} <= set(step) <= QTE_TEXT_OPTIONS and step["op"] == "text", "Invalid text instruction fields in step: %r" % step)
            qte_require(isinstance(step["name"], str) and bool(step["name"].strip()), "Text ID must be a non-empty string in step: %r" % step)
            qte_require(isinstance(step["text"], str), "Text content must be a string, instead got '%r' in step: %r" % (step["text"], step))

            qte_text_actions(step.get("action"))

            explicit_position = all(step.get(key) is not None for key in ("xpos", "ypos"))
            for key in ("at", "atl"):
                if key in step and not (key == "at" and explicit_position):
                    qte_visual_transform(step[key])

            qte_visual_transition(step.get("trans"))
            qte_visual_properties({key: step[key] for key in ("xpos", "ypos") if key in step})

            if "zorder" in step:
                qte_require(type(step["zorder"]) is int, "text.zorder must be an integer, not '%r'" % step["zorder"])

            if "font" in step:
                qte_require(step["font"] is None or (isinstance(step["font"], str) and bool(step["font"].strip())), "Text font must be a non-empty string or None, got '%r'" % step["font"])

            if "size" in step:
                qte_require(qte_number(step["size"]) and step["size"] > 0, "Text size must be a positive number, instead got '%r'" % step["size"])

            if "color" in step:
                qte_require(isinstance(step["color"], str) and bool(step["color"].strip()), "Text color must be a non-empty string, not '%r'" % type(step["color"]))

            if "reveal" in step:
                qte_require(type(step["reveal"]) is bool, "Text reveal must be a boolean, got %r" % step["reveal"])

            if "cps" in step:
                qte_require(qte_number(step["cps"]) and step["cps"] >= 0, "Text cps must be a non-negative number, received '%r'" % step["cps"])

        def _config(self, old, step):
            config = dict(old) if old is not None else {
                "text": step["text"],
                "at": "Center",
                "atl": None,
                "properties": {},
                "zorder": 0,
                "font": None,
                "size": None,
                "color": None,
                "reveal": True,
                "cps": None,
                "visible": True,
            }

            props = dict(config["properties"])
            explicit_position = all(step.get(key) is not None for key in ("xpos", "ypos"))

            if "at" in step and not explicit_position:
                config["at"] = step["at"]
                props.pop("xpos", None)
                props.pop("ypos", None)

            config["properties"] = qte_visual_merge_properties(props, {key: step[key] for key in ("xpos", "ypos") if key in step})

            for key in ("text", "atl", "zorder", "font", "size", "color", "reveal", "cps"):
                if key in step:
                    config[key] = step[key]

            return config

        def apply(self, step):
            self.validate(step)
            name = step["name"]
            old = self.items.get(name)
            config = None if old is None else self._config(old.config, step)
            recreated = False

            for action in qte_text_actions(step.get("action")):
                if action == "show":
                    if config is None:
                        config = self._config(None, step)

                        recreated = True

                    config["visible"] = True

                elif action == "hide":
                    if config is not None:
                        config["visible"] = False

                else:
                    config = None

            transition = qte_visual_transition(step.get("trans")) if preferences.transitions else None

            if config is None:
                if old is not None:
                    old.view.change(None, transition)

                    del self.items[name]

                    if old.view.drawing:
                        self.outgoing.append(old)

                    self.revision += 1

                return None

            changed = old is None or recreated or config != old.config or "atl" in step
            replay = transition is not None and config["visible"]

            if not changed and not replay:
                return None

            item = QTETextItem(name, self.serial + 1) if old is None or recreated else old
            item.configure(config, transition, restart_atl="atl" in step)

            if item is not old:
                self.serial += 1

            self.items[name] = item
            self.revision += 1

            return None

        def update(self, dt):
            for item in list(self.items.values()) + list(self.outgoing):
                was_drawing = item.view.drawing

                item.update(dt)

                if was_drawing != item.view.drawing:
                    self.revision += 1

            self.outgoing = [item for item in self.outgoing if item.view.drawing]

        def draw_order(self, foreground=False):
            items = list(self.items.values()) + list(self.outgoing)
            
            return sorted(
                (item for item in items if item.view.drawing and (item.config["zorder"] >= 0) == foreground),
                key=lambda item: (item.config["zorder"], item.serial),
            )

        def clear(self):
            if self.items or self.outgoing:
                self.items.clear()
                self.outgoing.clear()
                self.revision += 1
