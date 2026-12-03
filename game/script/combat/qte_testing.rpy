transform qte_button_appear:
    alpha 0.0
    zoom 0.7
    easeout 0.15 alpha 1.0 zoom 1.0

transform qte_button_press:
    easein 0.04 zoom 0.9
    easeout 0.1 zoom 1.0

transform qte_button_press_alt:
    easein 0.04 zoom 0.82
    easeout 0.14 zoom 1.0

transform qte_button_finish(success=True, reason="timeout"):
    easeout 0.25 alpha 0.0 zoom (1.25 if success else 0.7)

image beige = Solid("#998e56")

init 1 python:
    QTE_VIEWS["testing_dummy"] = {
        "idle": qte_clip("images/testing/combat_dummy/dummy_base", fit=True),
        "prepare": qte_clip("images/testing/combat_dummy/dummy_up", duration=0.4, fit=True),
        "attack": qte_clip("images/testing/combat_dummy/dummy_up_attack", duration=0.4, fit=True),
        "parry": qte_clip("images/testing/combat_dummy/dummy_parry", duration=0.4, fit=True),
    }

    QTE_VIEWS["average_dummy"] = QTE_VIEWS["testing_dummy"]
    QTE_VIEWS["strong_dummy"] = QTE_VIEWS["testing_dummy"]

    QTE_VIEWS["player"] = {
        "idle": qte_clip("images/testing/player/player_test_base", fit=True),
        "prepare": qte_clip("images/testing/player/player_test_prepare", fit=True),
        "attack": qte_clip("images/testing/player/player_test_attack", fit=True),
        "parry": qte_clip("images/testing/player/player_test_parry", duration=0.3, fit=True),
    }

    QTE_SKINS["animated_button"] = {
        "scale": 0.5,
    }

    sfx_test = [
        "audio/sounds/testing/sword_test_1",
        "audio/sounds/testing/sword_test_2",
        "audio/sounds/testing/sword_test_3",
    ]

    vfx_test = [
        "hpunch",
        "vpunch",
    ]

    demo = qte_script(
            qte_show("enemy", "idle", x=0.5, y=0.5),
            qte_show("player", "idle", y=0.65, scale=0.75),
            qte_text("test_title", "{b}QTE TEST{/b}", xpos=0.5, ypos=0.06, size=32, color="#FFFFFF", reveal=False, zorder=1),
            qte_say(what="Single"),

            qte_single(
                "test_single",
                duration=1.0,
                skin="small_d",
                on_start=(qte_play("enemy", "prepare")),
                on_success=(qte_play("player", "parry", wait=False, then="idle", sfx=qte_sfx(sfx_test, volume=0.3), effect=qte_effect(vfx_test)), qte_play("enemy", "attack", then="idle")),
            ),

            qte_say(what="Burst"),

            qte_burst(
                "test_burst",
                count=12,
                duration=4.0,
                threshold=0.8,
                skin="small_d",
                on_start=(qte_play("enemy", "prepare")),
                on_press=(qte_play("enemy", "attack", duration=0.2, then="prepare", then_duration=0.3), qte_play("player", "parry", duration=0.2, then="idle")),
                on_success=(qte_play("player", "parry", wait=False, then="idle"), qte_play("enemy", "attack", then="idle")),
            ),

            qte_say(what="Multi Click"),

            qte_burst(
                "test_multi_click",
                kind="multi_click",
                count=3,
                params={"clicks": 3},
                duration=8.0,
                skin="small_d",
                on_press=(qte_play("player", "parry", duration=0.2, then="idle"), qte_btn_visual("qte_button_press")),
                on_end=qte_btn_visual("qte_button_finish"),
            ),

            qte_say(what="Chain"),

            qte_chain(
                "test_chain",
                count=12,
                duration=1.0,
                skin="animated_button",
                on_start=(qte_play("enemy", "prepare"), qte_btn_visual("qte_button_appear")),
                on_press=(qte_play("enemy", "attack", duration=0.2, then="prepare", then_duration=0.3, sfx=qte_sfx(sfx_test, volume=0.3), effect=qte_effect(vfx_test)), qte_play("player", "parry", duration=0.2, then="idle"), qte_btn_visual("qte_button_press")),
                on_miss=qte_play("enemy", "attack", duration=0.1, then="prepare", then_duration=0.2),
                on_end=(qte_play("enemy", "attack", then="idle", wait=True), qte_btn_visual("qte_button_finish")),
                buttons=[qte_button(on_press=(qte_play("enemy", "attack"), qte_btn_visual("qte_button_press_alt")))],
                mirrored=qte_choice([True, False], mode="alternate", first="random"),
                mirror=["player", "enemy"],
                hint_line=True,
                layout="random",
                source="enemy",
                target="player",
                difficulty="hard",
            ),

            qte_say(what="Timed"),

            qte_timed(
                "test_timed",
                count=12,
                interval=0.3,
                duration=1.0,
                threshold=0.8,
                on_start=(qte_play("enemy", "prepare"), qte_btn_visual("qte_button_appear")),
                on_press=(qte_play("enemy", "attack", duration=0.2, then="prepare", then_duration=0.3, sfx=qte_sfx(qte_choice(sfx_test, mode="avoid_last", last=1), volume=[0.3, 0.4, 0.3]), effect=qte_effect(vfx_test)), qte_play("player", "parry", duration=0.2, then="idle"), qte_btn_visual("qte_button_press")),
                on_miss=qte_play("enemy", "attack", duration=0.1, then="prepare", then_duration=0.2),
                on_end=(qte_play("enemy", "attack", then="idle", wait=True), qte_btn_visual("qte_button_finish")),
                layout="random",
                skin="small_d",
                hint_line=True,
                source="enemy",
                target="player",
                difficulty="hard",
            ),

            qte_text("test_title", "", action="remove", trans="dissolve"),
            qte_say(what="Fim"),
            qte_end("test_finished"),
        )
        
label qte_testing:
    scene beige with fade

    call qte_scene(
        "patterns_test",
        player_stats=plr,
        cast=("enemy", "average_dummy", "enemy"),
        script=demo,
    )

    $ summary = _return
    $ end_result = summary["qtes"][-1]["reason"]

    "Resultado da cena: [end_result]."

    return