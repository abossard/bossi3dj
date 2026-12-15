"""City data: copper emission, blue emission, reflectance and power reach.

The float32 image uses linear values and bottom-up rows. Pixel centres map
u = atan2(x, z + 16000) / (2*pi) + .5, v = asin(y / 16000) / pi + .5.
"""

import numpy as np

from .architecture import districts
from .layout import plane,survey
from .section import BLOCK,guides,street_point,trunk


RADIUS = 16000.0
TAU = 2.0 * np.pi


def _hash(x, y, seed):
    a = np.asarray(x, dtype=np.int64).astype(np.uint32)
    b = np.asarray(y, dtype=np.int64).astype(np.uint32)
    n = a * np.uint32(374761393) + b * np.uint32(668265263)
    n = n ^ np.uint32((int(seed) * 1442695041) & 0xFFFFFFFF)
    n = (n ^ (n >> 13)) * np.uint32(1274126177)
    return ((n ^ (n >> 16)) & np.uint32(0xFFFFFF)).astype(np.float32) / 16777216.0


def _directions(lon, lat):
    c = np.cos(lat)
    return np.stack((c * np.sin(lon), np.sin(lat), c * np.cos(lon)), axis=-1)


def _route(image, xyz, strength, blue=0.0, width=0.48):
    height, size = image.shape[:2]
    xyz = xyz / np.linalg.norm(xyz, axis=1, keepdims=True)
    u = (np.arctan2(xyz[:, 0], xyz[:, 2]) / TAU + 0.5) * size - 0.5
    v = (np.arcsin(np.clip(xyz[:, 1], -1, 1)) / np.pi + 0.5) * height - 0.5
    ix, iy = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    step = np.sqrt(np.diff(np.unwrap(u * TAU / size) * size / TAU) ** 2 + np.diff(v) ** 2)
    dose = np.clip(np.r_[step, step[-1]], 0.08, 1.2).astype(np.float32)
    flat = image.reshape(-1, 4)
    for dy in (-1, 0, 1, 2):
        yy = np.clip(iy + dy, 0, height - 1)
        for dx in (-1, 0, 1, 2):
            xx = (ix + dx) % size
            weight = np.exp(-((ix + dx - u) ** 2 + (iy + dy - v) ** 2) / (2 * width * width))
            weight *= dose / (TAU * width * width)
            indices = yy * size + xx
            np.add.at(flat[:, 0], indices, weight * strength)
            if np.any(blue):
                np.add.at(flat[:, 1], indices, weight * blue)
            np.maximum.at(flat[:, 3], indices, np.minimum(0.85, weight * 2))


def _city(image, lon, lat, radius, identity, seed, modern=False):
    height, width = image.shape[:2]
    angular = radius / RADIUS * 1.2
    ymin = max(0, int((lat - angular) / np.pi * height + height * 0.5))
    ymax = min(height, int((lat + angular) / np.pi * height + height * 0.5) + 2)
    half = min(width // 2, int(angular / max(0.12, np.cos(lat + np.sign(lat) * angular)) / TAU * width) + 3)
    centre = int((lon / TAU + 0.5) * width)
    columns = np.arange(centre - half, centre + half + 1) % width
    rows = np.arange(ymin, ymax)
    u = ((columns + 0.5) / width - 0.5) * TAU
    v = ((rows + 0.5) / height - 0.5) * np.pi
    dl = u[None, :] - lon
    sv, cv = np.sin(v[:, None]), np.cos(v[:, None])
    front = sv * np.sin(lat) + cv * np.cos(lat) * np.cos(dl)
    east = cv * np.sin(dl)
    north = sv * np.cos(lat) - cv * np.sin(lat) * np.cos(dl)
    x = (RADIUS * east / np.maximum(front, 0.1)).astype(np.float32)
    y = (RADIUS * north / np.maximum(front, 0.1)).astype(np.float32)
    rng = np.random.default_rng(np.random.SeedSequence([seed & 0xFFFFFFFF, identity]))
    angle = np.arctan2(y, x)
    stretch = rng.uniform(0.75, 1.25)
    radial = np.sqrt((x * stretch) ** 2 + (y / stretch) ** 2)
    phase = rng.uniform(0, TAU)
    boundary = 1 + 0.12 * np.sin(angle * 3 + phase) + 0.07 * np.sin(angle * 7 - phase)
    boundary += 0.035 * np.sin(x / 190 + y / 320)
    r = radial / boundary
    reach = np.clip((radius - r) / (radius * 0.28), 0, 1)
    district = 0.5 + 0.25 * np.sin(x / 337 + np.sin(y / 541) * 2 + phase)
    district += 0.19 * np.sin(y / 239 + np.sin(x / 418) * 1.7 - phase)
    decay = 0.55 + 0.26 * np.sin(x / 341 + np.sin(y / 612) * 2) + 0.19 * np.sin(y / 191 - x / 803)
    density = reach * np.clip(decay + district * 0.25 - 0.25, 0, 1)
    canal = np.abs(y - radius * 0.17 - np.sin(x / (radius * 0.28) + phase) * radius * 0.17)
    density *= np.clip((canal - radius * 0.025) / (radius * 0.06), 0.07, 1)
    pixels = TAU * RADIUS / width
    aa = pixels * 0.7
    sx = x + np.sin(y / 331 + phase) * 190 + np.sin(x / 481) * 95
    sy = y + np.sin(x / 419 - phase) * 170 + np.sin(y / 293) * 65
    course = np.sin(sx / 243 + np.sin(sy / 371) * 2.2)
    course += 0.61 * np.sin(sy / 189 + np.sin(sx / 517) * 1.8 + phase)
    course += 0.24 * np.sin((sx - sy) / 97)
    street = np.exp(-(course / (0.035 + aa / 260)) ** 2)
    street *= density * np.clip(district * 2 - 0.15, 0, 1) * rng.uniform(0.2, 0.65)
    block = np.clip(0.5 + np.sin(sx / 307 + sy / 541) * 0.3 + np.sin(sy / 223 - sx / 437) * 0.2, 0, 1)
    cell = _hash(np.floor(sx / 23), np.floor(sy / 27), seed + identity * 71 + 8)
    windows = np.maximum(0, (cell - 0.81) / 0.19) ** 3
    windows *= np.clip(np.abs(course) * 4, 0, 1)
    windows *= density * (0.2 + block * 1.4) * (block > 0.22)
    copper = street + windows * rng.uniform(0.9, 2.8)
    blue = windows * (block > 0.82) * (0.25 if modern else 0.045)
    reflectance = (0.035 + block * 0.29) * density * np.clip(np.abs(course) * 5, 0.2, 1)
    reflectance += (cell > 0.93) * density * 0.09
    ring_count = int(rng.integers(3, 8))
    radii = np.sort(rng.uniform(0.12, 0.96, ring_count)) * radius
    for index, ring_radius in enumerate(radii):
        wriggle = np.sin(angle * (5 + index % 3) + phase) * radius * 0.012
        distance = np.abs(r + wriggle - ring_radius)
        line_width = rng.uniform(7, 19)
        ring = np.exp(-(distance / (line_width + aa * 0.65)) ** 2)
        gate = np.sin(angle * (3 + index % 5) + phase + index * 2.1)
        gate += 0.4 * np.sin(angle * 13 - index)
        gate = np.clip((gate + 0.22) * 3.5, 0, 1)
        ring *= gate * reach * line_width / (line_width + aa * 0.65)
        copper += ring * rng.uniform(1.8, 5.5)
        blue += ring * (0.8 if modern and index % 3 == 0 else 0)
        reflectance += ring * 0.05
    for index in range(int(rng.integers(3, 7))):
        direction = rng.uniform(0, TAU)
        cross = x * np.sin(direction) - y * np.cos(direction)
        along = x * np.cos(direction) + y * np.sin(direction)
        cross += np.sin(along / (radius * 0.21) + phase) * radius * 0.065
        branch = np.exp(-(cross / (11 + aa * 0.6)) ** 2) * reach
        branch *= np.clip((along + radius * 0.22) / (radius * 0.18), 0, 1)
        copper += branch * rng.uniform(0.5, 2.2)
        if modern and index == 0:
            blue += branch * 2
    copper *= np.clip(0.4 + density * 1.8, 0, 1)
    blue *= reach
    patch = image[rows[:, None], columns[None, :]]
    patch[:, :, 0] += copper
    patch[:, :, 1] += blue
    patch[:, :, 2] = np.maximum(patch[:, :, 2], reflectance)
    patch[:, :, 3] = np.maximum(patch[:, :, 3], density)
    image[rows[:, None], columns[None, :]] = patch


def _exchange(image, seed):
    """Replace the speculative orbital cities over the footprint of the built streets."""
    height,width=image.shape[:2]
    half=int(width*np.arctan(3950/RADIUS)/TAU)+4
    columns=np.arange(width//2-half,width//2+half)
    rows=np.arange(height//2-half,height//2+half)
    lon=((columns+.5)/width-.5)*TAU
    lat=((rows+.5)/height-.5)*np.pi
    east=np.broadcast_to(RADIUS*np.tan(lon)[None,:],(len(rows),len(columns)))
    north=RADIUS*np.tan(lat[:,None])/np.cos(lon[None,:])
    x,y=survey(east,north)
    distance=np.maximum(np.abs(x),np.abs(y))
    reach=np.clip((2810-distance)/790,0,1)
    reach=reach**2*(3-2*reach)
    patch=image[rows[:,None],columns[None,:]]
    patch[:,:,:2]*=1-reach[:,:,None]
    patch[:,:,3]=np.maximum(patch[:,:,3],.68*reach)
    image[rows[:,None],columns[None,:]]=patch
    for edge,material,offset,z,length,beam,power in guides():
        if offset==0:continue
        count=max(2,int(np.ceil(length*width*3/(TAU*RADIUS))))
        x,y=street_point(edge,np.linspace(-length/2,length/2,count),offset)
        east,north=plane(x,y)
        xyz=np.stack((east,north,np.full_like(east,RADIUS)),axis=-1)
        _route(image,xyz,power if material=="amber" else 0.,blue=power if material=="route" else 0.,width=.56)
    positions=np.array([lot["position"][:2] for lot in districts(seed)])
    east,north=plane(*positions.T)
    u=np.floor((np.arctan2(east,RADIUS)/TAU+.5)*width).astype(int)
    v=np.floor((np.arctan2(north,np.hypot(east,RADIUS))/np.pi+.5)*height).astype(int)
    lamps=_hash(positions[:,0],positions[:,1],seed)
    np.maximum.at(image[:,:,0],(v,u),.022+.64*lamps**4)
    np.maximum.at(image[:,:,1],(v,u),.24*(1-lamps)**4)


def _belt_latitude(lon):
    blend = np.clip((np.abs(lon) - 0.125) / 0.3, 0, 1)
    blend = blend * blend * (3 - 2 * blend)
    return blend * (np.sin(lon * 2) * 0.1 + np.sin(lon * 5) * 0.035)


def _trunk(longitude):
    latitude = _belt_latitude(longitude)
    xyz = _directions(longitude, latitude)
    local = np.abs(longitude) < np.arctan(4200 / RADIUS)
    x = RADIUS * np.tan(longitude[local])
    y = RADIUS * np.tan(latitude[local]) / np.cos(longitude[local])
    path=np.array(trunk())*BLOCK
    straight=np.flatnonzero(np.diff(path[:,1]))[0] if np.any(np.diff(path[:,1])) else len(path)-1
    along=path[:,0].astype(float)
    along[straight:]=np.linspace(along[straight],along[-1],len(along)-straight)
    route_x=np.where(np.abs(x)>along[-1],x,np.interp(x,along,path[:,0]))
    route_y=np.interp(x,along,path[:,1])
    east, north = plane(route_x,route_y)
    blend = np.clip((np.abs(x) - 2200) / 2000, 0, 1)
    blend = blend * blend * (3 - 2 * blend)
    xyz[local, 0] = east * (1 - blend) + x * blend
    xyz[local, 1] = north * (1 - blend) + y * blend
    xyz[local, 2] = RADIUS
    return xyz / np.linalg.norm(xyz, axis=-1, keepdims=True)


def atlas(seed, width=4096):
    """Return HxWx4 linear float32 city data; H=W//2, bottom-up.

    R and G are emission weights, B is reflectance, A is local power reach.
    A is not opacity. The city has no timed effects or global light pulse.
    """
    if not isinstance(width, (int, np.integer)) or width < 64 or width % 2:
        raise ValueError("width must be an even integer of at least 64")
    seed = int(seed) & 0xFFFFFFFF
    height = width // 2
    image = np.zeros((height, width, 4), dtype=np.float32)
    lon = ((np.arange(width, dtype=np.float32) + 0.5) / width - 0.5) * TAU
    for start in range(0, height, 128):
        stop = min(height, start + 128)
        lat = ((np.arange(start, stop, dtype=np.float32) + 0.5) / height - 0.5) * np.pi
        x = np.cos(lat[:, None]) * np.sin(lon[None, :])
        y = np.sin(lat[:, None])
        z = np.cos(lat[:, None]) * np.cos(lon[None, :])
        grain = np.sin(x * 611 + y * 439 + z * 773 + seed % 541)
        strata = np.sin(x * 29 + z * 17) * np.sin(y * 37 - x * 13)
        image[start:stop, :, 2] = 0.012 + (grain + 1) * 0.008 + (strata + 1) * 0.009
        sx = x * RADIUS + np.sin(z * 79) * 180 + np.sin(y * 37) * 120
        sy = y * RADIUS + np.sin(x * 61) * 150 + np.sin(z * 43) * 110
        small = _hash(np.floor(sx / 34), np.floor(sy / 31), seed + 731)
        parcel = 0.5 + np.sin(x * 103 + z * 71) * np.sin(y * 97 - x * 53) * 0.24
        parcel += np.sin(z * 307 - y * 127 + x * 173) * 0.18
        vein = np.sin(x * 91 + y * 37 + z * 59 + np.sin(y * 71 + z * 23) * 2.1)
        vein += np.sin(z * 113 - x * 67 + y * 43) * 0.55 + np.sin(y * 181 + z * 131) * 0.25
        lane = np.exp(-(vein / 0.035) ** 2) * (0.02 + parcel * 0.035)
        active = np.clip(0.35 + strata * 0.4 + parcel * 0.35, 0.05, 1)
        micro = np.maximum(0, (small - 0.984) / 0.016) ** 2 * active * 0.55
        image[start:stop, :, 0] += lane * active + micro
        image[start:stop, :, 1] += micro * (parcel > 0.78) * 0.3
        image[start:stop, :, 2] += (0.025 + parcel * 0.12) * np.clip(np.abs(vein) * 7, 0.3, 1)
        image[start:stop, :, 3] += 0.035 + active * 0.12
    rng = np.random.default_rng(seed)
    cities = [(0.0, 0.0, 5100), (-0.56, 0.28, 3950), (0.54, -0.18, 3300),
              (0.18, 0.58, 2800), (-0.27, -0.64, 2100), (0.9, 0.42, 1800)]
    for _ in range(17):
        cities.append((rng.uniform(-np.pi, np.pi), rng.uniform(-1.05, 1.05), rng.uniform(1600, 4400)))
    major_count = len(cities)
    for i in range(66):
        parent = cities[int(rng.integers(major_count))]
        angle = rng.uniform(0, TAU)
        offset = rng.uniform(0.1, 0.38)
        lat = np.clip(parent[1] + np.sin(angle) * offset, -1.29, 1.29)
        lon = (parent[0] + np.cos(angle) * offset / max(0.3, np.cos(lat)) + np.pi) % TAU - np.pi
        cities.append((lon, lat, np.exp(rng.uniform(np.log(300), np.log(1550)))))
    for i, (lon, lat, radius) in enumerate(cities):
        _city(image, lon, lat, radius, i, seed, modern=i % 9 == 3)
    positions = _directions(np.array([c[0] for c in cities]), np.array([c[1] for c in cities]))
    links = set()
    reached = {0}
    while len(reached) < len(cities):
        first = np.array(sorted(reached))
        remaining = np.array(sorted(set(range(len(cities))) - reached))
        distance = 1 - positions[first] @ positions[remaining].T
        near = np.unravel_index(np.argmin(distance), distance.shape)
        i, j = int(first[near[0]]), int(remaining[near[1]])
        links.add(tuple(sorted((i, j))))
        reached.add(j)
    for i in range(len(cities)):
        distances = 1 - positions @ positions[i]
        neighbours = np.argsort(distances)[1:3 if i < major_count else 2]
        for j in neighbours:
            links.add(tuple(sorted((i, int(j)))))
    for index, (i, j) in enumerate(sorted(links)):
        start, end = positions[i], positions[j]
        angle = np.arccos(np.clip(np.dot(start, end), -1, 1))
        samples = max(24, int(angle / TAU * width * 2.5))
        t = np.linspace(0, 1, samples)
        normal = np.cross(start, end)
        normal /= max(1e-8, np.linalg.norm(normal))
        xyz = (np.sin((1 - t) * angle)[:, None] * start + np.sin(t * angle)[:, None] * end) / max(1e-8, np.sin(angle))
        bend = np.sin(t * np.pi) * np.sin(t * TAU + index) * angle * 0.06
        xyz += bend[:, None] * normal
        _route(image, xyz, 0.55 + (index % 5) * 0.22, blue=0.65 if index % 13 == 0 else 0)
    for i, (lon, lat, _) in enumerate(cities[:major_count]):
        if abs(lat) < 0.14:
            continue
        t = np.linspace(0, 1, max(96, int(abs(lat) * width)))
        start_lat = _belt_latitude(np.asarray(lon))
        path_lon = lon + np.sin(t * np.pi) * np.sin(t * TAU + i) * 0.065
        path_lat = start_lat + (lat - start_lat) * t
        _route(image, _directions(path_lon, path_lat), 0.6, blue=0.28 if i % 4 == 0 else 0, width=0.48)
    _exchange(image,seed)
    lon=np.linspace(-np.pi,np.pi,max(1024,width*8))
    strength=1.15+3.65*np.exp(-(lon/.74)**4)
    strength*=.82+np.sin(lon*61+np.sin(lon*13))*.18
    _route(image,_trunk(lon),strength,width=.58)
    image[:, :, :2] = np.minimum(image[:, :, :2], 12)
    image[:, :, 2:] = np.clip(image[:, :, 2:], 0, 1)
    cap = max(2, width // 1024)
    for row in range(cap):
        blend = (row / cap) ** 2
        for index in (row, height - 1 - row):
            average = np.mean(image[index], axis=0)
            image[index] = image[index] * blend + average * (1 - blend)
    return image


def guide_distance(size=2048):
    """Distance in metres to each built light run, limited to 48 m."""
    coords=((np.arange(size,dtype=np.float32)+.5)/size-.5)*4096
    data=np.ones((size,size,4),np.float32)
    for edge,key,offset,_,length,width,power in guides():
        x,y=street_point(edge,across=offset)
        horizontal=edge[0][1]==edge[1][1]
        dx,dy=(length/2,width/2) if horizontal else (width/2,length/2)
        a,b=np.searchsorted(coords,(x-dx-50,x+dx+50))
        c,d=np.searchsorted(coords,(y-dy-50,y+dy+50))
        dist=np.hypot(np.maximum(0,np.abs(coords[None,a:b]-x)-dx),
                      np.maximum(0,np.abs(coords[c:d,None]-y)-dy))
        layer=0 if offset==0 else 1 if key=="amber" else 2
        target=data[c:d,a:b,layer]
        np.minimum(target,dist/48.,out=target)
    return data
