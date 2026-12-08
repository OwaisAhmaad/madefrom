import json, sys
ROOT = sys.argv[1]
R = json.load(open(f"{ROOT}/research/topics/chocolate.json"))
ST = {s["id"]: s for s in R["stages"]}
STYLE = ("Style: cinematic macro shot, shallow depth of field, warm industrial lighting, dark moody background, "
         "documentary look, slow smooth camera movement, no people's faces, no text, no logos.")

def sc(n, stage_ids, dur, narr, on, anim, action, prompt, cam, sfx, trans="fade", role="process", light="Warm amber key light, dark hall"):
    ids = stage_ids if isinstance(stage_ids, list) else [stage_ids]
    if role == "process":
        start, end = ST[ids[0]]["start_material"], ST[ids[-1]]["end_material"]
        src = ST[ids[0]]["sources"][0] if ST[ids[0]]["sources"] else "general"
        notes = " ".join(ST[i]["notes"] for i in ids)
        stage = " + ".join(ST[i]["name"] for i in ids)
    else:
        start = end = "finished chocolate bar"
        src, notes, stage = ("hook" if role == "hook" else "brand"), "Framing scene, no process claim.", role.upper()
    media = anim if anim.startswith("assets/") else f"procedural:{anim}"
    return {"n": n, "role": role, "stage_id": stage_ids, "stage": stage, "duration": dur,
            "start_material": start, "action": action, "end_material": end,
            "narration": narr, "on_screen": on, "visual": action, "prompt": prompt,
            "camera": cam, "lighting": light, "motion": cam, "sfx": sfx, "transition": trans,
            "source": src, "footage_source": "Procedural animation (illustration), automation/visuals/motion.py" if role != "cta" else "Brand end card",
            "accuracy_notes": notes, "media": media,
            "media_type": "procedural"}

doc = [
 sc(1, "hook", 6, "Before this chocolate bar reaches your hands, it travels thousands of kilometers and passes through dozens of machines. In this film, we'll follow every stage, in order, from the farm to the factory to the box. And the journey begins somewhere you might not expect.",
    "Where does chocolate begin?", "hook_snap", "A finished bar snaps in half", "Slow motion extreme close-up of a glossy dark chocolate bar snapping in half, crumbs falling. " + STYLE,
    "Extreme close-up, slow push-in", "snap", role="hook"),
 sc(2, "farming", 8, "On farms near the equator, cocoa trees carry their fruit right on the trunk and the thick branches. As the pods ripen, many of them turn a deep yellow or orange. It takes roughly eight hundred and eighty dried beans to make a single kilogram of cocoa, so every pod counts.",
    "Cocoa farming", "pod_tree@0-0.5", "Pods hang on the trunk and sway", "Cocoa tree trunk with ripe yellow-orange pods, tropical farm, morning light. " + STYLE,
    "Slow tilt down the trunk", "rustle"),
 sc(3, "harvest", 7, "When a pod is ready, it's cut from the tree by hand, with a sharp blade. The work is careful and slow. The pods are gathered, and the next step usually happens right there on the farm.",
    "Harvesting", "pod_tree@0.5-1", "A blade cuts one pod free and it drops", "A hand-held blade cuts a ripe cocoa pod from the trunk. " + STYLE,
    "Medium close-up, locked off", "chop"),
 sc(4, "pod_opening", 8, "The pod is split open. Inside are around thirty to forty seeds, wrapped in a sweet, sticky white pulp. These seeds are cocoa beans. Right now they taste bitter and nothing like chocolate, and everything that follows is about transforming them.",
    "Opening the pod", "pod_open", "Pod halves separate, beans in pulp appear", "Cocoa pod split open by hand revealing white pulp around rows of beans. " + STYLE,
    "Macro, slow push-in", "wet_crack"),
 sc(5, "fermentation", 9, "The beans and pulp are piled into wooden boxes or heaps, often covered with banana leaves. For about five to seven days, they ferment. The temperature, the humidity, and how often the beans are turned for air all shape the flavor that this bar will have, months from now.",
    "Fermented 5-7 days", "ferment", "Leaves lifted off a warm, steaming box of beans", "Wooden fermentation box of wet cocoa beans covered with banana leaves, steam rising. " + STYLE,
    "Close-up, leaves pulled away", "rustle"),
 sc(6, "drying", 8, "Next, the beans are spread out to dry, often in the sun on mats or raised beds, and turned again and again. By the end, they hold only about six to seven percent moisture, dry enough to be stored and shipped.",
    "Sun-dried", "drying", "A rake turns beans; wet beans become dry", "Top-down shot of cocoa beans on wooden drying racks, a rake turning them in bright sun. " + STYLE,
    "Overhead tracking with the rake", "rake"),
 sc(7, "transport", 9, "The dried beans are packed into jute sacks, usually sixty to sixty-five kilograms each, and shipped across the ocean to chocolate factories. Some beans also travel loose, in bulk, because that can cost up to a third less than shipping in bags.",
    "Shipped in jute sacks", "transport", "Truck of sacks reaches the port; a crane loads the ship", "Jute sacks of cocoa beans loaded by crane onto a cargo ship at a port. " + STYLE,
    "Wide shot, slow pan right", "roast"),
 sc(8, "cleaning", 8, "At the factory, every delivery is inspected first. Then the beans are cleaned: shaking sieves and streams of air remove dust, stones, and anything that isn't a cocoa bean. Beans from different origins can then be blended, following the factory's recipe.",
    "Cleaned and sorted", "cleaning", "Beans travel down a shaking sieve; debris falls through", "Industrial vibrating sieve cleaning cocoa beans, debris falling through the mesh. " + STYLE,
    "Side tracking along the sieve", "rake"),
 sc(9, "roasting", 9, "Now the beans are roasted, typically at about one hundred and five to one hundred and fifty degrees Celsius, often for twenty to thirty minutes. Roasting deepens the flavor, dries the beans to about two percent moisture, and loosens each thin shell. Some makers do it the other way round: they remove the shells first, and roast only the inner pieces.",
    "Roasted 105-150°C", "roasting", "Beans tumble inside a hot rotating drum", "Cocoa beans tumbling inside a rotating industrial roasting drum, warm glow, light smoke. " + STYLE,
    "Close-up through the drum door", "roast"),
 sc(10, "winnowing", 8, "The roasted beans are cracked into pieces, and a stream of air blows the light shells away. What's left are cocoa nibs, and they are more than half cocoa butter. Factories tune this step carefully, because it has a big effect on how much usable cocoa they get.",
    "Shells off, nibs stay", "winnow_grind@0-0.5", "Crusher cracks beans; shells blow sideways; nibs fall", "Machine cracking roasted cocoa beans, shells blown away by air, dark nibs falling. " + STYLE,
    "Follow the nibs down", "grind"),
 sc(11, "grinding", 8, "The nibs are ground. The heat of grinding melts the cocoa butter, and the solid nibs turn into a thick, dark liquid called chocolate liquor. Some of this liquor is pressed to make cocoa butter and cocoa powder. But for our bar, it heads to the mixer.",
    "Ground into liquor", "winnow_grind@0.5-1", "Rollers grind nibs; a stream of liquor pours out", "Cocoa nibs ground between steel rollers into thick glossy chocolate liquor. " + STYLE,
    "Tilt down with the stream", "grind"),
 sc(12, "mixing", 8, "Following the recipe, the liquor is mixed with sugar and extra cocoa butter. For milk chocolate, milk is added too. The ingredients are weighed and dosed automatically, batch after batch, so that every bar comes out the same.",
    "Mixed to the recipe", "mixing", "Hoppers dose ingredients into a turning mixer", "Industrial mixer with dosing hoppers adding sugar and cocoa butter to chocolate liquor. " + STYLE,
    "High angle over the bowl", "churn"),
 sc(13, "refining", 8, "At this point, the mixture would still feel gritty on your tongue. So it runs between heavy steel rollers, often in two stages, finishing on a five-roll refiner. The particles are crushed down to about a fortieth of a millimeter, and the paste comes off the top roller as fine flakes.",
    "Refined to ~0.025 mm", "refining", "Paste climbs a stack of rollers; fine flakes come off the top", "Five-roll chocolate refiner, thin chocolate film on polished rollers, flakes scraped off. " + STYLE,
    "Diagonal track up the rollers", "grind"),
 sc(14, "conching", 9, "Then comes conching. Machines stir and knead the warm chocolate, sometimes for as little as six hours, sometimes for around three days. Unwanted sharp flavors and moisture escape, the cocoa butter coats every particle, and the texture turns silky smooth.",
    "Conched for hours", "conche@0.55-1", "A roller kneads waves of chocolate in a tank", "Stainless conching machine kneading waves of liquid chocolate, slow hypnotic motion. " + STYLE,
    "Slow push-in on the surface", "churn"),
 sc(15, "tempering", 9, "Before it becomes a bar, the chocolate is tempered: heated, cooled, and gently warmed again under precise control. For dark chocolate, that can mean about forty-five degrees, then down to about twenty-seven, then back up to about thirty-one. Milk and white chocolate use different temperatures. Done right, tempering gives the bar its shine and its clean snap.",
    "Tempered: 45 → 27 → 31°C", "tempering", "Temperature curve drawn as the tank stirs", "Chocolate tempering machine stirring glossy chocolate, temperature display. " + STYLE,
    "Locked off, rack focus to display", "churn"),
 sc(16, "molding", 8, "The tempered chocolate is pumped to the molding line and deposited into each cavity of the molds. The molds are then shaken, to level the chocolate and knock out any air bubbles.",
    "Into the molds", "mold_pour@0-0.6", "Nozzle fills mold cavities moving along the belt", "Tempered chocolate deposited into bar molds on a conveyor. " + STYLE,
    "Conveyor-following side track", "pour"),
 sc(17, "cooling", 8, "The filled molds travel through a long cooling tunnel, where cool, dry air helps the chocolate set. Many tunnels have at least three zones, and the last one is slightly warmer, so that water doesn't condense on the cold chocolate.",
    "Through the cooling tunnel", "cooling", "Molds pass through a chilled tunnel; chocolate sets", "Chocolate molds moving through an industrial cooling tunnel, cool air. " + STYLE,
    "Side track alongside the tunnel", "churn"),
 sc(18, "demolding", 7, "Once set, the molds are flipped over and tapped, and the finished bars drop out. If tempering and cooling were done right, the bars release cleanly and keep their gloss.",
    "Out of the molds", "demold", "Mold flips; bars fall onto the belt", "Chocolate mold inverted and tapped, bars dropping onto a conveyor. " + STYLE,
    "Medium shot, slow-motion drop", "snap"),
 sc(19, "inspection", 7, "Before packing, the bars are checked, and any broken or misshapen ones are pushed aside. A bar that doesn't look right never reaches the shelf.",
    "Quality checked", "inspection", "Bars pass a scanner gate; a broken bar is rejected", "Chocolate bars on a conveyor passing an inspection gate. " + STYLE,
    "Conveyor-following shot", "snap"),
 sc(20, "packaging", 7, "Then machines wrap each bar at high speed, sealing it inside its wrapper.",
    "Wrapped", "packaging", "Bare bars go in, wrapped bars come out", "Flow-wrapping machine wrapping chocolate bars in orange film. " + STYLE,
    "Side track through the wrapper", "rustle"),
 sc(21, "boxing", 7, "And finally, the wrapped bars are packed into boxes, ready to ship to the shops where you'll find them.",
    "Boxed and ready", "boxing", "Wrapped bars drop into boxes moving down the line", "Wrapped chocolate bars dropping into cardboard boxes on a conveyor. " + STYLE,
    "Wide conveyor shot", "rake"),
 sc(22, "outro", 9, "From a pod on a tree, through fermentation, sunlight, fire and steel, to the bar in your hand. The next time you snap a piece, you'll know how far it has traveled. Everything has a beginning. This is MadeFrom.",
    "Everything has a beginning", "mold_pour@0.62-1", "The finished bar rises in the light", "Hero shot of a glossy dark chocolate bar. " + STYLE,
    "Slow push-in", "snap", role="hook"),
 sc(23, "cta", 5, "Subscribe, and we'll show you how something new is made, every week.",
    "Subscribe for more", "assets/branding/endcard_long_1920x1080.png", "Brand end card", "", "Static", None, role="cta"),
]

short = [
 sc(1, "hook", 3, "This chocolate bar started as a fruit.", "This started as a FRUIT", "hook_snap", "A finished bar snaps in half",
    "Slow motion extreme close-up of a glossy dark chocolate bar snapping in half. " + STYLE, "Extreme close-up", "snap", role="hook"),
 sc(2, "harvest", 3, "Cocoa pods are cut from the tree by hand.", "Cut from the tree", "pod_tree@0.4-1", "A blade cuts one pod free",
    "A hand-held blade cuts a ripe cocoa pod from the trunk. " + STYLE, "Medium close-up", "chop"),
 sc(3, "pod_opening", 3, "Inside: dozens of beans in sweet, white pulp.", "30-40 beans per pod", "pod_open", "Pod opens, beans appear",
    "Cocoa pod split open revealing white pulp and beans. " + STYLE, "Macro push-in", "wet_crack"),
 sc(4, "fermentation", 3, "They ferment for about a week. That's where the flavor begins.", "Fermented ~1 week", "ferment", "Leaves lifted off steaming beans",
    "Wooden box of fermenting cocoa beans under banana leaves, steam rising. " + STYLE, "Close-up", "rustle"),
 sc(5, "drying", 2.5, "Then they dry in the sun.", "Sun-dried", "drying", "Rake turns drying beans",
    "Cocoa beans drying on racks in the sun, top-down. " + STYLE, "Overhead track", "rake"),
 sc(6, "transport", 3, "Sacks of dried beans cross the ocean to the factory.", "Shipped to the factory", "transport@0.15-0.9", "Sacks loaded onto a ship",
    "Jute sacks of cocoa beans loaded onto a cargo ship. " + STYLE, "Wide pan", "roast"),
 sc(7, "roasting", 2.5, "There, they're roasted.", "Roasted", "roasting", "Beans tumble in a hot drum",
    "Cocoa beans tumbling in a rotating roasting drum. " + STYLE, "Close-up", "roast"),
 sc(8, ["winnowing", "grinding"], 4, "Cracked, stripped of their shells, and ground into liquid chocolate liquor.", "Nibs into chocolate liquor", "winnow_grind", "Shells blown off; nibs ground to liquor",
    "Cocoa beans cracked, shells blown away, nibs ground into chocolate liquor. " + STYLE, "Tilt down with the material", "grind"),
 sc(9, "mixing", 2.5, "Sugar and cocoa butter go in,", "Mixed", "mixing@0-0.55", "Hoppers dose sugar and cocoa butter",
    "Mixer with hoppers adding sugar and cocoa butter. " + STYLE, "High angle", "churn"),
 sc(10, "conching", 3, "and hours of stirring make it silky smooth.", "Conched for hours", "conche@0.55-1", "Roller kneads waves of chocolate",
    "Conching machine kneading liquid chocolate. " + STYLE, "Push-in", "churn"),
 sc(11, "tempering", 2.5, "It's tempered for shine and snap,", "Tempered", "tempering", "Temperature curve 45-27-31°C",
    "Chocolate tempering machine with temperature display. " + STYLE, "Locked off", "churn"),
 sc(12, "molding", 2.5, "poured into molds,", "Molded", "mold_pour@0-0.6", "Nozzle fills molds on the belt",
    "Chocolate deposited into bar molds on a conveyor. " + STYLE, "Conveyor track", "pour"),
 sc(13, "cooling", 2.5, "cooled until it sets,", "Cooled", "cooling", "Molds pass through the cooling tunnel",
    "Chocolate molds in a cooling tunnel. " + STYLE, "Side track", "churn"),
 sc(14, "demolding", 2.5, "and released as a bar.", "Demolded", "demold", "Mold flips; bars drop",
    "Mold flipped, chocolate bars dropping onto a conveyor. " + STYLE, "Medium shot", "snap"),
 sc(15, "packaging", 2.5, "Then it's wrapped, ready for you.", "Wrapped", "packaging", "Bars wrapped at speed",
    "Flow-wrapper wrapping chocolate bars. " + STYLE, "Side track", "rustle"),
 sc(16, "cta", 3, "Want the full journey? Watch our documentary.", "Full story on MadeFrom", "assets/branding/endcard_shorts_1080x1920.png",
    "Brand end card", "", "Static", None, role="cta"),
]

base = {"topic": "How Chocolate Is Made", "pillar": "How Food Is Made", "raw_material": "cocoa beans",
        "audience": "Curious English-speaking viewers, 13-45", "status": "script_ready",
        "research": "research/topics/chocolate.json", "sources": R["sources"], "needs_verification": [],
        "continuity_bible": R["continuity_bible"],
        "related_ideas": ["How cocoa butter is made", "How milk chocolate differs from dark", "How candy bars are packaged"],
        "style_suffix": STYLE}
d1 = dict(base, id="chocolate-documentary", format="long",
          angle="Follow one bar's journey from a pod on a tree to a box on a truck, every stage in order.",
          hook=doc[0]["narration"], closing_line=doc[-2]["narration"], cta=doc[-1]["narration"],
          research_summary="All 20 stages in order: farming, harvesting, opening pods, fermentation, drying, shipping, cleaning, roasting, winnowing, grinding, mixing, refining, conching, tempering, molding, cooling, demolding, inspection, wrapping and boxing.",
          scenes=doc)
d2 = dict(base, id="chocolate-short", format="shorts",
          angle="The most visual stages of the chocolate journey in under a minute (simplified; cleaning, refining, inspection and boxing are skipped).",
          hook=short[0]["narration"], closing_line=short[-2]["narration"], cta=short[-1]["narration"],
          research_summary="Key stages only, in the correct order: harvest, pod opening, fermentation, drying, shipping, roasting, winnowing and grinding, mixing, conching, tempering, molding, cooling, demolding and wrapping.",
          scenes=short)
for d in (d1, d2):
    json.dump(d, open(f"{ROOT}/content/scripts/{d['id']}.json", "w"), indent=2, ensure_ascii=False)
print("ok", len(doc), len(short))
