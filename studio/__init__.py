from .projects import PROJECTS, RUNTIME, SLOTS, project

if SLOTS:
    project("carrier-swarm", "three", "Three Show", "Dawn Carrier + Swarm",
            "magic/projects/carrier-swarm.magic", "studio/films/media/dawn_carrier.jpg",
            ["magic/three_show_magic.py"], RUNTIME + ["Apple silicon", "WebGPU"])
    PROJECTS["carrier-swarm"]["machines"] = (
        {"id": "dawn_carrier", "title": "Dawn Carrier"},
        {"id": "swarm_variations", "title": "Swarm variations"},
    )
    PROJECTS["carrier-swarm"]["films"] = {"dawn_carrier": "dawn_carrier", "swarm_variations": "armillary"}
