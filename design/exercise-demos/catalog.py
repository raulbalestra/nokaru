"""
The exercise catalogue: every move a demo is planned for, by category.

Each row: id, Portuguese name, English name, equipment, primary muscles, secondary muscles, level.
Muscle ids are the regions in muscles.py. Ids of the 34 moves in the app's beginner plan are kept
exactly as the app has them (IN_PLAN); `status` says which demos exist.

  python3 catalog.py            # writes catalog.json and prints a summary
"""
import json
from pathlib import Path

# The 34 ids of the app's library (app/src/features/exercises/imageSearch.ts)
IN_PLAN = {
    "leg-press", "goblet-squat", "box-squat-bw", "chest-press", "db-bench", "incline-pushup", "seated-row",
    "db-row", "cable-row", "band-row", "lat-pulldown", "assisted-pullup", "cable-pulldown-1arm", "db-pullover",
    "band-pulldown", "seated-leg-curl", "lying-leg-curl", "db-rdl", "glute-bridge", "shoulder-press",
    "db-shoulder-press", "high-incline-db-press", "standing-db-press", "band-overhead-press", "warmup-bike",
    "finisher-easy", "incline-walk", "core-stretch-finisher", "dead-bug", "bird-dog", "plank", "hip-flexor",
    "doorway-chest", "hamstring",
}
DONE = {"leg-press"}

I, M, A = "iniciante", "intermediário", "avançado"

CATEGORIES = {
    "pernas": ("Pernas: quadríceps", [
        ("leg-press", "Leg press 45°", "Leg press", "máquina", ["quads", "glutes"], ["hamstrings", "adductors"], I),
        ("goblet-squat", "Agachamento goblet no banco", "Goblet squat to bench", "halter", ["quads", "glutes"], ["adductors", "abs"], I),
        ("box-squat-bw", "Agachamento no banco (peso do corpo)", "Bodyweight box squat", "peso do corpo", ["quads", "glutes"], ["adductors"], I),
        ("bw-squat", "Agachamento livre (peso do corpo)", "Bodyweight squat", "peso do corpo", ["quads", "glutes"], ["adductors", "calves"], I),
        ("back-squat", "Agachamento com barra", "Barbell back squat", "barra", ["quads", "glutes"], ["adductors", "lower_back", "abs"], M),
        ("front-squat", "Agachamento frontal", "Front squat", "barra", ["quads"], ["glutes", "abs", "upper_back"], A),
        ("hack-squat", "Hack squat", "Hack squat machine", "máquina", ["quads"], ["glutes", "adductors"], M),
        ("smith-squat", "Agachamento no Smith", "Smith machine squat", "smith", ["quads", "glutes"], ["adductors"], I),
        ("leg-extension", "Cadeira extensora", "Leg extension", "máquina", ["quads"], [], I),
        ("split-squat", "Agachamento búlgaro", "Bulgarian split squat", "halter", ["quads", "glutes"], ["adductors", "hamstrings"], M),
        ("lunge", "Afundo", "Dumbbell lunge", "halter", ["quads", "glutes"], ["adductors", "hamstrings"], I),
        ("walking-lunge", "Afundo caminhando", "Walking lunge", "halter", ["quads", "glutes"], ["adductors", "calves"], M),
        ("step-up", "Subida no banco", "Step-up", "halter", ["quads", "glutes"], ["hamstrings", "calves"], I),
        ("wall-sit", "Cadeirinha na parede", "Wall sit", "peso do corpo", ["quads"], ["glutes"], I),
        ("sissy-squat", "Sissy squat", "Sissy squat", "peso do corpo", ["quads"], ["abs"], A),
    ]),
    "posterior": ("Posteriores da coxa e glúteos", [
        ("seated-leg-curl", "Cadeira flexora", "Seated leg curl", "máquina", ["hamstrings"], ["calves"], I),
        ("lying-leg-curl", "Mesa flexora", "Lying leg curl", "máquina", ["hamstrings"], ["calves", "glutes"], I),
        ("db-rdl", "Stiff com halteres", "Dumbbell Romanian deadlift", "halter", ["hamstrings", "glutes"], ["lower_back", "forearms"], I),
        ("bb-rdl", "Stiff com barra", "Barbell Romanian deadlift", "barra", ["hamstrings", "glutes"], ["lower_back", "forearms", "upper_back"], M),
        ("deadlift", "Levantamento terra", "Conventional deadlift", "barra", ["glutes", "hamstrings", "lower_back"], ["quads", "upper_back", "forearms"], A),
        ("sumo-deadlift", "Terra sumô", "Sumo deadlift", "barra", ["glutes", "adductors", "quads"], ["hamstrings", "lower_back", "forearms"], A),
        ("glute-bridge", "Ponte de glúteo", "Glute bridge", "peso do corpo", ["glutes"], ["hamstrings"], I),
        ("hip-thrust", "Elevação de quadril com barra", "Barbell hip thrust", "barra", ["glutes"], ["hamstrings", "quads"], M),
        ("single-leg-bridge", "Ponte com uma perna", "Single-leg glute bridge", "peso do corpo", ["glutes"], ["hamstrings", "abs"], I),
        ("good-morning", "Bom dia", "Good morning", "barra", ["hamstrings", "lower_back"], ["glutes"], M),
        ("cable-kickback", "Coice no cabo", "Cable glute kickback", "cabo", ["glutes"], ["hamstrings"], I),
        ("hip-abduction", "Cadeira abdutora", "Hip abduction machine", "máquina", ["glutes"], [], I),
        ("hip-adduction", "Cadeira adutora", "Hip adduction machine", "máquina", ["adductors"], [], I),
        ("kettlebell-swing", "Swing com kettlebell", "Kettlebell swing", "kettlebell", ["glutes", "hamstrings"], ["lower_back", "abs", "forearms"], M),
        ("nordic-curl", "Flexão nórdica", "Nordic hamstring curl", "peso do corpo", ["hamstrings"], ["glutes"], A),
    ]),
    "panturrilha": ("Panturrilhas", [
        ("standing-calf-raise", "Panturrilha em pé", "Standing calf raise", "máquina", ["calves"], [], I),
        ("seated-calf-raise", "Panturrilha sentado", "Seated calf raise", "máquina", ["calves"], [], I),
        ("leg-press-calf", "Panturrilha no leg press", "Leg press calf raise", "máquina", ["calves"], [], I),
        ("single-leg-calf", "Panturrilha unilateral no degrau", "Single-leg calf raise", "peso do corpo", ["calves"], [], I),
        ("tibialis-raise", "Elevação de tibial", "Tibialis raise", "peso do corpo", ["shins"], [], I),
    ]),
    "peito": ("Peito", [
        ("chest-press", "Supino máquina", "Seated chest press", "máquina", ["chest"], ["front_shoulders", "triceps"], I),
        ("db-bench", "Supino reto com halteres", "Dumbbell bench press", "halter", ["chest"], ["front_shoulders", "triceps"], I),
        ("bb-bench", "Supino reto com barra", "Barbell bench press", "barra", ["chest"], ["front_shoulders", "triceps"], M),
        ("incline-db-press", "Supino inclinado com halteres", "Incline dumbbell press", "halter", ["chest", "front_shoulders"], ["triceps"], I),
        ("incline-bb-press", "Supino inclinado com barra", "Incline barbell press", "barra", ["chest", "front_shoulders"], ["triceps"], M),
        ("decline-press", "Supino declinado", "Decline bench press", "barra", ["chest"], ["triceps"], M),
        ("pushup", "Flexão de braço", "Push-up", "peso do corpo", ["chest"], ["triceps", "front_shoulders", "abs"], I),
        ("incline-pushup", "Flexão inclinada", "Incline push-up", "peso do corpo", ["chest"], ["triceps", "front_shoulders"], I),
        ("knee-pushup", "Flexão com joelhos", "Knee push-up", "peso do corpo", ["chest"], ["triceps", "front_shoulders"], I),
        ("db-fly", "Crucifixo com halteres", "Dumbbell fly", "halter", ["chest"], ["front_shoulders"], I),
        ("pec-deck", "Voador (peck deck)", "Pec deck", "máquina", ["chest"], ["front_shoulders"], I),
        ("cable-crossover", "Crossover no cabo", "Cable crossover", "cabo", ["chest"], ["front_shoulders"], M),
        ("dips-chest", "Paralelas (peito)", "Chest dip", "paralelas", ["chest", "triceps"], ["front_shoulders"], A),
    ]),
    "costas": ("Costas", [
        ("lat-pulldown", "Puxada frontal", "Lat pulldown", "máquina", ["lats"], ["biceps", "upper_back", "rear_shoulders"], I),
        ("assisted-pullup", "Barra fixa assistida", "Assisted pull-up", "máquina", ["lats"], ["biceps", "upper_back"], I),
        ("pullup", "Barra fixa", "Pull-up", "barra fixa", ["lats"], ["biceps", "upper_back", "forearms"], A),
        ("chinup", "Barra fixa supinada", "Chin-up", "barra fixa", ["lats", "biceps"], ["upper_back"], A),
        ("cable-pulldown-1arm", "Puxada unilateral no cabo", "Single-arm cable pulldown", "cabo", ["lats"], ["biceps"], I),
        ("close-grip-pulldown", "Puxada com triângulo", "Close-grip pulldown", "máquina", ["lats"], ["biceps", "upper_back"], I),
        ("straight-arm-pulldown", "Pulldown com braços estendidos", "Straight-arm pulldown", "cabo", ["lats"], ["triceps", "abs"], I),
        ("db-pullover", "Pullover com halter", "Dumbbell pullover", "halter", ["lats", "chest"], ["triceps"], I),
        ("band-pulldown", "Puxada com elástico", "Band lat pulldown", "elástico", ["lats"], ["biceps"], I),
        ("seated-row", "Remada sentada máquina", "Seated row machine", "máquina", ["upper_back", "lats"], ["biceps", "rear_shoulders"], I),
        ("cable-row", "Remada baixa no cabo", "Seated cable row", "cabo", ["upper_back", "lats"], ["biceps", "rear_shoulders"], I),
        ("db-row", "Remada unilateral com halter", "One-arm dumbbell row", "halter", ["lats", "upper_back"], ["biceps", "rear_shoulders"], I),
        ("bb-row", "Remada curvada com barra", "Barbell bent-over row", "barra", ["upper_back", "lats"], ["biceps", "lower_back", "rear_shoulders"], M),
        ("t-bar-row", "Remada cavalinho", "T-bar row", "barra", ["upper_back", "lats"], ["biceps", "lower_back"], M),
        ("chest-supported-row", "Remada apoiada no banco", "Chest-supported dumbbell row", "halter", ["upper_back", "lats"], ["biceps", "rear_shoulders"], I),
        ("inverted-row", "Remada invertida", "Inverted row", "barra", ["upper_back", "lats"], ["biceps", "abs"], I),
        ("band-row", "Remada com elástico", "Band seated row", "elástico", ["upper_back", "lats"], ["biceps"], I),
        ("back-extension", "Extensão lombar no banco romano", "Back extension", "banco", ["lower_back"], ["glutes", "hamstrings"], I),
        ("superman", "Super-homem", "Superman", "peso do corpo", ["lower_back"], ["glutes", "upper_back"], I),
        ("shrug", "Encolhimento com halteres", "Dumbbell shrug", "halter", ["upper_back"], ["forearms"], I),
    ]),
    "ombros": ("Ombros", [
        ("shoulder-press", "Desenvolvimento máquina", "Seated shoulder press machine", "máquina", ["front_shoulders"], ["triceps", "side_shoulders"], I),
        ("db-shoulder-press", "Desenvolvimento com halteres sentado", "Seated dumbbell shoulder press", "halter", ["front_shoulders", "side_shoulders"], ["triceps"], I),
        ("standing-db-press", "Desenvolvimento com halteres em pé", "Standing dumbbell press", "halter", ["front_shoulders", "side_shoulders"], ["triceps", "abs"], I),
        ("high-incline-db-press", "Supino inclinado alto com halteres", "High-incline dumbbell press", "halter", ["front_shoulders", "chest"], ["triceps"], I),
        ("band-overhead-press", "Desenvolvimento com elástico", "Band overhead press", "elástico", ["front_shoulders"], ["triceps"], I),
        ("ohp", "Desenvolvimento militar com barra", "Barbell overhead press", "barra", ["front_shoulders", "side_shoulders"], ["triceps", "abs", "upper_back"], M),
        ("arnold-press", "Desenvolvimento Arnold", "Arnold press", "halter", ["front_shoulders", "side_shoulders"], ["triceps"], M),
        ("lateral-raise", "Elevação lateral", "Dumbbell lateral raise", "halter", ["side_shoulders"], ["upper_back"], I),
        ("cable-lateral-raise", "Elevação lateral no cabo", "Cable lateral raise", "cabo", ["side_shoulders"], [], I),
        ("front-raise", "Elevação frontal", "Dumbbell front raise", "halter", ["front_shoulders"], ["chest"], I),
        ("rear-delt-fly", "Crucifixo invertido", "Rear delt fly", "halter", ["rear_shoulders"], ["upper_back"], I),
        ("reverse-pec-deck", "Voador invertido", "Reverse pec deck", "máquina", ["rear_shoulders"], ["upper_back"], I),
        ("face-pull", "Face pull", "Cable face pull", "cabo", ["rear_shoulders", "upper_back"], ["biceps"], I),
        ("upright-row", "Remada alta", "Upright row", "barra", ["side_shoulders", "upper_back"], ["biceps"], M),
    ]),
    "biceps": ("Bíceps", [
        ("db-curl", "Rosca direta com halteres", "Dumbbell curl", "halter", ["biceps"], ["forearms"], I),
        ("bb-curl", "Rosca direta com barra", "Barbell curl", "barra", ["biceps"], ["forearms"], I),
        ("hammer-curl", "Rosca martelo", "Hammer curl", "halter", ["biceps", "forearms"], [], I),
        ("incline-curl", "Rosca no banco inclinado", "Incline dumbbell curl", "halter", ["biceps"], ["forearms"], M),
        ("preacher-curl", "Rosca Scott", "Preacher curl", "máquina", ["biceps"], ["forearms"], I),
        ("cable-curl", "Rosca no cabo", "Cable curl", "cabo", ["biceps"], ["forearms"], I),
        ("concentration-curl", "Rosca concentrada", "Concentration curl", "halter", ["biceps"], [], I),
    ]),
    "triceps": ("Tríceps", [
        ("pushdown", "Tríceps na polia", "Cable triceps pushdown", "cabo", ["triceps"], [], I),
        ("rope-pushdown", "Tríceps corda", "Rope pushdown", "cabo", ["triceps"], [], I),
        ("overhead-ext", "Tríceps francês com halter", "Overhead dumbbell extension", "halter", ["triceps"], [], I),
        ("skull-crusher", "Tríceps testa", "Skull crusher", "barra", ["triceps"], [], M),
        ("bench-dip", "Mergulho no banco", "Bench dip", "banco", ["triceps"], ["chest", "front_shoulders"], I),
        ("close-grip-bench", "Supino fechado", "Close-grip bench press", "barra", ["triceps", "chest"], ["front_shoulders"], M),
        ("kickback", "Tríceps coice", "Dumbbell kickback", "halter", ["triceps"], [], I),
        ("diamond-pushup", "Flexão diamante", "Diamond push-up", "peso do corpo", ["triceps", "chest"], ["front_shoulders"], M),
    ]),
    "antebraco": ("Antebraços e pegada", [
        ("wrist-curl", "Rosca de punho", "Wrist curl", "halter", ["forearms"], [], I),
        ("reverse-wrist-curl", "Rosca de punho invertida", "Reverse wrist curl", "halter", ["forearms"], [], I),
        ("farmer-walk", "Caminhada do fazendeiro", "Farmer's walk", "halter", ["forearms", "upper_back"], ["abs", "calves"], I),
        ("dead-hang", "Pendurar na barra", "Dead hang", "barra fixa", ["forearms"], ["lats"], I),
    ]),
    "core": ("Core e abdômen", [
        ("plank", "Prancha", "Front plank", "peso do corpo", ["abs"], ["obliques", "front_shoulders", "glutes"], I),
        ("side-plank", "Prancha lateral", "Side plank", "peso do corpo", ["obliques"], ["abs", "side_shoulders"], I),
        ("dead-bug", "Dead bug", "Dead bug", "peso do corpo", ["abs"], ["obliques"], I),
        ("bird-dog", "Bird dog (perdigueiro)", "Bird dog", "peso do corpo", ["lower_back", "abs"], ["glutes", "rear_shoulders"], I),
        ("crunch", "Abdominal crunch", "Crunch", "peso do corpo", ["abs"], [], I),
        ("reverse-crunch", "Abdominal infra", "Reverse crunch", "peso do corpo", ["abs"], ["obliques"], I),
        ("hanging-knee-raise", "Elevação de joelhos na barra", "Hanging knee raise", "barra fixa", ["abs"], ["forearms", "obliques"], M),
        ("leg-raise", "Elevação de pernas deitado", "Lying leg raise", "peso do corpo", ["abs"], ["obliques"], I),
        ("cable-crunch", "Abdominal no cabo", "Cable crunch", "cabo", ["abs"], ["obliques"], M),
        ("russian-twist", "Giro russo", "Russian twist", "peso do corpo", ["obliques"], ["abs"], I),
        ("pallof-press", "Pallof press", "Pallof press", "cabo", ["obliques", "abs"], [], I),
        ("ab-wheel", "Roda abdominal", "Ab wheel rollout", "roda", ["abs"], ["lats", "front_shoulders"], A),
        ("mountain-climber", "Escalador", "Mountain climber", "peso do corpo", ["abs"], ["front_shoulders", "quads"], I),
        ("hollow-hold", "Canoa", "Hollow body hold", "peso do corpo", ["abs"], ["obliques"], M),
    ]),
    "alongamento": ("Alongamento e mobilidade", [
        ("hip-flexor", "Alongamento do flexor do quadril", "Half-kneeling hip flexor stretch", "peso do corpo", ["quads"], ["abs"], I),
        ("doorway-chest", "Alongamento de peito na porta", "Doorway chest stretch", "peso do corpo", ["chest"], ["front_shoulders"], I),
        ("hamstring", "Alongamento de posteriores sentado", "Seated hamstring stretch", "peso do corpo", ["hamstrings"], ["calves"], I),
        ("quad-stretch", "Alongamento de quadríceps em pé", "Standing quad stretch", "peso do corpo", ["quads"], [], I),
        ("calf-stretch", "Alongamento de panturrilha na parede", "Wall calf stretch", "peso do corpo", ["calves"], [], I),
        ("figure-four", "Alongamento de glúteo (figura 4)", "Figure-four glute stretch", "peso do corpo", ["glutes"], [], I),
        ("childs-pose", "Postura da criança", "Child's pose", "peso do corpo", ["lats", "lower_back"], [], I),
        ("cat-cow", "Gato e vaca", "Cat-cow", "peso do corpo", ["lower_back", "abs"], [], I),
        ("thoracic-rotation", "Rotação torácica", "Thoracic rotation", "peso do corpo", ["upper_back", "obliques"], [], I),
        ("cross-body-shoulder", "Alongamento de ombro cruzado", "Cross-body shoulder stretch", "peso do corpo", ["rear_shoulders"], [], I),
        ("triceps-stretch", "Alongamento de tríceps", "Overhead triceps stretch", "peso do corpo", ["triceps"], ["lats"], I),
        ("core-stretch-finisher", "Finalização: core e alongamento", "Core and stretch finisher", "peso do corpo", ["abs"], ["hamstrings", "chest"], I),
    ]),
    "cardio": ("Cardio", [
        ("warmup-bike", "Bicicleta (aquecimento)", "Exercise bike warm-up", "bicicleta", ["quads"], ["calves", "glutes"], I),
        ("finisher-easy", "Bicicleta leve (final)", "Easy bike finisher", "bicicleta", ["quads"], ["calves"], I),
        ("incline-walk", "Caminhada inclinada na esteira", "Incline treadmill walk", "esteira", ["calves", "glutes"], ["hamstrings", "quads"], I),
        ("rower", "Remo ergômetro", "Rowing machine", "remo", ["upper_back", "quads"], ["lats", "biceps", "hamstrings"], I),
        ("elliptical", "Elíptico (transport)", "Elliptical", "elíptico", ["quads", "glutes"], ["calves", "chest"], I),
        ("stair-climber", "Escada (simulador)", "Stair climber", "escada", ["glutes", "quads"], ["calves"], I),
        ("jumping-jack", "Polichinelo", "Jumping jack", "peso do corpo", ["calves"], ["side_shoulders", "quads"], I),
        ("burpee", "Burpee", "Burpee", "peso do corpo", ["quads", "chest"], ["abs", "triceps", "glutes"], M),
        ("jump-rope", "Pular corda", "Jump rope", "corda", ["calves"], ["forearms", "quads"], I),
    ]),
}


def build():
    rows = []
    for cat, (label, items) in CATEGORIES.items():
        for (id_, pt, en, equip, prim, sec, level) in items:
            rows.append(dict(id=id_, nome=pt, name_en=en, categoria=cat, categoria_nome=label, equipamento=equip,
                             primarios=prim, secundarios=sec, nivel=level, no_plano=id_ in IN_PLAN,
                             status="pronto" if id_ in DONE else "a fazer"))
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate id"
    missing = IN_PLAN - set(ids)
    assert not missing, f"plan ids missing from the catalogue: {missing}"
    from muscles import MUSCLES
    for r in rows:
        for m in r["primarios"] + r["secundarios"]:
            assert m in MUSCLES, f"{r['id']}: unknown muscle {m}"
    return rows


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    rows = build()
    Path(__file__).with_name("catalog.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(rows)} exercícios, {sum(r['no_plano'] for r in rows)} do plano atual, "
          f"{sum(r['status'] == 'pronto' for r in rows)} prontos")
    for cat, (label, items) in CATEGORIES.items():
        print(f"  {label}: {len(items)}")
