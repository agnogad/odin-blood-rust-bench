package main

import "core:fmt"
import "core:math"
import "core:os"
import "core:strconv"
import "core:time"

PI :: math.PI
SOLAR_MASS :: 4.0 * PI * PI
DAYS_PER_YEAR :: 365.24

Body :: struct {
	x, y, z:    f64,
	vx, vy, vz: f64,
	mass:       f64,
}

initial_bodies :: proc() -> [5]Body {
	return [5]Body{
		{
			x = 0.0, y = 0.0, z = 0.0,
			vx = 0.0, vy = 0.0, vz = 0.0,
			mass = SOLAR_MASS,
		},
		{
			x = 4.84143144246472090e+00,
			y = -1.16032004402742839e+00,
			z = -1.03622044471123109e-01,
			vx = 1.66007664274403694e-03 * DAYS_PER_YEAR,
			vy = 7.69901118419740425e-03 * DAYS_PER_YEAR,
			vz = -6.90460016972063023e-05 * DAYS_PER_YEAR,
			mass = 9.54791938424326609e-04 * SOLAR_MASS,
		},
		{
			x = 8.34336671824457987e+00,
			y = 4.12479856412430479e+00,
			z = -4.03523417114321381e-01,
			vx = -2.76742510726862411e-03 * DAYS_PER_YEAR,
			vy = 4.99852801234917238e-03 * DAYS_PER_YEAR,
			vz = 2.30417297573763929e-05 * DAYS_PER_YEAR,
			mass = 2.85885980666130812e-04 * SOLAR_MASS,
		},
		{
			x = 1.28943695621391310e+01,
			y = -1.51111514016986312e+01,
			z = -2.23307578892655734e-01,
			vx = 2.96460137564761618e-03 * DAYS_PER_YEAR,
			vy = 2.37847173959480950e-03 * DAYS_PER_YEAR,
			vz = -2.96589568540237556e-05 * DAYS_PER_YEAR,
			mass = 4.36624404335156298e-05 * SOLAR_MASS,
		},
		{
			x = 1.53796971148509165e+01,
			y = -2.59193146099879641e+01,
			z = 1.79258772950371181e-01,
			vx = 2.68067772490389322e-03 * DAYS_PER_YEAR,
			vy = 1.62824170038242295e-03 * DAYS_PER_YEAR,
			vz = -9.51592254519715870e-05 * DAYS_PER_YEAR,
			mass = 5.15138902046611451e-05 * SOLAR_MASS,
		},
	}
}

offset_momentum :: proc(bodies: ^[5]Body) {
	px, py, pz: f64
	for b in bodies {
		px += b.vx * b.mass
		py += b.vy * b.mass
		pz += b.vz * b.mass
	}
	bodies[0].vx = -px / SOLAR_MASS
	bodies[0].vy = -py / SOLAR_MASS
	bodies[0].vz = -pz / SOLAR_MASS
}

energy :: proc(bodies: ^[5]Body) -> f64 {
	e: f64 = 0.0
	for i in 0 ..< 5 {
		bi := bodies[i]
		e += 0.5 * bi.mass * (bi.vx * bi.vx + bi.vy * bi.vy + bi.vz * bi.vz)
		for j in (i + 1) ..< 5 {
			bj := bodies[j]
			dx := bi.x - bj.x
			dy := bi.y - bj.y
			dz := bi.z - bj.z
			dist := math.sqrt_f64(dx * dx + dy * dy + dz * dz)
			e -= (bi.mass * bj.mass) / dist
		}
	}
	return e
}

advance :: proc(bodies: ^[5]Body, dt: f64) {
	for i in 0 ..< 5 {
		for j in (i + 1) ..< 5 {
			dx := bodies[i].x - bodies[j].x
			dy := bodies[i].y - bodies[j].y
			dz := bodies[i].z - bodies[j].z
			dsq := dx * dx + dy * dy + dz * dz
			dist := math.sqrt_f64(dsq)
			mag := dt / (dsq * dist)
			mi := bodies[i].mass * mag
			mj := bodies[j].mass * mag
			bodies[i].vx -= dx * mj
			bodies[i].vy -= dy * mj
			bodies[i].vz -= dz * mj
			bodies[j].vx += dx * mi
			bodies[j].vy += dy * mi
			bodies[j].vz += dz * mi
		}
	}
	for &b in bodies {
		b.x += dt * b.vx
		b.y += dt * b.vy
		b.z += dt * b.vz
	}
}

main :: proc() {
	n := 20_000_000
	if len(os.args) > 1 {
		if v, ok := strconv.parse_int(os.args[1]); ok && v >= 0 {
			n = v
		}
	}

	start := time.tick_now()
	bodies := initial_bodies()
	offset_momentum(&bodies)
	e0 := energy(&bodies)
	for _ in 0 ..< n {
		advance(&bodies, 0.01)
	}
	e1 := energy(&bodies)
	elapsed_ns := time.duration_nanoseconds(time.tick_since(start))

	fmt.printf("BENCH=nbody LANG=odin CHECKSUM=%.9f,%.9f INTERNAL_NS=%d\n", e0, e1, elapsed_ns)
}
