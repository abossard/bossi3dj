from .projects import PROJECTS, RUNTIME, SLOTS, project

if SLOTS:
    project("carrier-swarm", "three", "Three Show", "The Crossing + Swarm",
            "magic/projects/carrier-swarm.magic", "studio/films/media/crossing.jpg",
            ["magic/three_show_magic.py"], RUNTIME + ["Apple silicon", "WebGPU"])
    PROJECTS["carrier-swarm"]["machines"] = (
        {"id": "dawn_carrier", "title": "The Crossing"},
        {"id": "swarm_variations", "title": "Swarm variations"},
    )
    PROJECTS["carrier-swarm"]["films"] = {"dawn_carrier": "crossing", "swarm_variations": "armillary"}
