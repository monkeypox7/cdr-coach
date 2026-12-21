"""Client A: Test Client Alpha - fresh graduate, ACADEMIC projects only, no employer letter. All data invented."""
import math
import shutil
from pathlib import Path

import lib

CODE = "SAMPLE-A"
FOLDER = "A_fresh-graduate_academic-only_SAMPLE-A"
NAME = "Test Client Alpha"

UNI = "Riverbend University of Technology"
PROGRAM = "Bachelor of Engineering (Mechanical Engineering)"
SUPERVISOR = "Dr. Imogen Placeholder"

PERIODS = {1: "Aug 2018 - Dec 2018", 2: "Jan 2019 - Jun 2019", 3: "Aug 2019 - Dec 2019", 4: "Jan 2020 - Jun 2020",
           5: "Aug 2020 - Dec 2020", 6: "Jan 2021 - Jun 2021", 7: "Aug 2021 - Dec 2021", 8: "Jan 2022 - Jun 2022"}
CURRICULUM = {
    1: [("Engineering Mathematics I", 3), ("Engineering Physics", 3), ("Engineering Chemistry", 3),
        ("Engineering Drawing", 2), ("Basic Electrical Engineering", 3), ("Communication Skills", 2)],
    2: [("Engineering Mathematics II", 3), ("Programming Fundamentals", 3), ("Engineering Mechanics", 3),
        ("Basic Electronics", 3), ("Material Science", 3), ("Technical Writing", 2)],
    3: [("Engineering Mathematics III", 3), ("Thermodynamics I", 3), ("Strength of Materials I", 3),
        ("Fluid Mechanics", 3), ("Manufacturing Technology I", 3), ("Computer Aided Drawing", 2)],
    4: [("Numerical Methods", 3), ("Thermodynamics II", 3), ("Strength of Materials II", 3),
        ("Kinematics of Machines", 3), ("Electrical Machines", 3), ("Materials Testing Laboratory", 1)],
    5: [("Dynamics of Machines", 3), ("Applied Thermodynamics", 3), ("Metrology and Measurement", 3),
        ("Engineering Economics", 2), ("Fluid Machinery", 3), ("Machine Drawing", 2)],
    6: [("Heat Transfer", 3), ("Machine Design I", 3), ("Manufacturing Processes", 3), ("Mechanical Vibration", 3),
        ("Control Systems", 3), ("Heat Transfer Laboratory", 1)],
    7: [("Finite Element Analysis", 3), ("Refrigeration and Air Conditioning", 3), ("Machine Design II", 3),
        ("Computer Aided Design", 3), ("Industrial Management", 2), ("Project I", 2)],
    8: [("Project II (Final Year Project)", 4), ("Renewable Energy Systems", 3), ("Power Plant Engineering", 3),
        ("Computer Aided Manufacturing", 3), ("Professional Practice and Ethics", 2), ("Mechatronics", 3)],
}


# ================================================================= P1: tensile test + FEA (lab research, small, team of 3)
def width_at(x):
    """Flat dog-bone width (mm) along its 200 mm length: 20 mm grips, 12.5 mm gauge, smooth shoulders."""
    if x < 50 or x > 150:
        return 20.0
    if 75 <= x <= 125:
        return 12.5
    u = (x - 50) / 25 if x < 75 else (150 - x) / 25
    return 20 - 7.5 * (1 - math.cos(math.pi * u)) / 2


T_MM, GAUGE_W, GAUGE_L, F_KN = 3.0, 12.5, 50.0, 6.0
A0 = GAUGE_W * T_MM
SIG_NOM = F_KN * 1000 / A0
# (width, thickness, yield MPa, UTS MPa, fracture strain) per specimen, as measured
MS_SPEC = [("MS-1", 12.48, 3.02, 304, 443, 0.248), ("MS-2", 12.52, 3.01, 309, 447, 0.241), ("MS-3", 12.50, 2.99, 302, 441, 0.252)]
SS_SPEC = [("SS-1", 12.51, 3.00, 283, 607, 0.512), ("SS-2", 12.49, 3.02, 288, 612, 0.523), ("SS-3", 12.50, 3.01, 286, 609, 0.505)]
SUM_E = sum(L / a for L, a in ((50, 60), (25, 48), (50, 37.5), (25, 48), (50, 60)))  # sum of L/A over the 200 mm length, mm^-1 * mm^2/mm


def curve(kind, spec, n=260):
    _, _, _, sy, su, ef = spec
    E = 201000.0 if kind == "MS" else 191000.0
    xs, ys = [], []
    if kind == "MS":
        ey, epl, eu = 312 / E, 0.02, 0.18
        for e in lin(0, ey, 30):
            xs.append(e); ys.append(E * e)
        for e in lin(ey, epl, 40):
            xs.append(e); ys.append(sy - 4 + 2 * math.sin(e * 900))
        for e in lin(epl, eu, 80):
            xs.append(e); ys.append((sy - 2) + (su - sy + 2) * (1 - ((eu - e) / (eu - epl)) ** 2))
        for e in lin(eu, ef, 40):
            xs.append(e); ys.append(su - (su * 0.2) * ((e - eu) / (ef - eu)) ** 2)
    else:
        ey = sy / E + 0.002
        for e in lin(0, sy / E, 25):
            xs.append(e); ys.append(E * e)
        for e in lin(sy / E, 0.45, 120):
            xs.append(e); ys.append(su - (su - sy) * math.exp(-(e - ey) / 0.11))
        for e in lin(0.45, ef, 25):
            xs.append(e); ys.append(su - su * 0.12 * ((e - 0.45) / (ef - 0.45)) ** 2)
    return [100 * v for v in xs], ys


def lin(a, b, n):
    return lib.lin(a, b, n)


def p1_figures(out):
    f = {}
    # dimension drawing
    sc, ox, oy = 4.2, 70, 150
    im, dr = _canvas(1000, 420)
    top = [(ox + x * sc, oy - width_at(x) / 2 * sc) for x in lin(0, 200, 201)]
    bot = [(ox + x * sc, oy + width_at(x) / 2 * sc) for x in lin(200, 0, 201)]
    dr.polygon(top + bot, outline=(0, 0, 0), fill=(236, 240, 246))
    dr.line(top + bot + [top[0]], fill=(0, 0, 0), width=3)
    fn, fb = lib.font(17), lib.font(20, True)
    dr.text((300, 14), "Flat dog-bone tensile specimen (all dimensions in mm, thickness 3)", font=fb, fill=(0, 0, 0))
    _dim_h(dr, ox, ox + 200 * sc, 300, "200 overall length", fn)
    _dim_h(dr, ox + 75 * sc, ox + 125 * sc, 250, "50 gauge length", fn)
    _dim_h(dr, ox, ox + 50 * sc, 250, "50 grip", fn)
    _dim_h(dr, ox + 150 * sc, ox + 200 * sc, 250, "50 grip", fn)
    _dim_v(dr, ox - 25, oy - 10 * sc, oy + 10 * sc, "20", fn)
    _dim_v(dr, ox + 100 * sc, oy - 6.25 * sc, oy + 6.25 * sc, "12.5", fn)
    dr.text((ox + 56 * sc, oy - 105), "shoulder radius R12.5", font=fn, fill=(180, 40, 40))
    dr.text((ox + 3, 380), "Material: mild steel and stainless steel 304, plate 3 mm (ASTM E8/E8M plate type)", font=fn, fill=(0, 0, 0))
    im.save(out / "fig_dogbone_specimen_dimensions_drawing.png"); f["dim"] = out / "fig_dogbone_specimen_dimensions_drawing.png"
    # stress-strain
    ms, ss = curve("MS", MS_SPEC[0]), curve("SS", SS_SPEC[0])
    lib.plot_xy(out / "fig_stress_strain_curves_mild_steel_stainless_steel_304.png", "Engineering stress-strain curves (UTM test)",
                "Engineering strain (%)", "Engineering stress (MPa)",
                [dict(label="Mild steel (MS-1)", x=ms[0], y=ms[1], color=lib.NAVY),
                 dict(label="Stainless steel 304 (SS-1)", x=ss[0], y=ss[1], color=lib.RED)], xlim=(0, 55), ylim=(0, 700))
    f["ss"] = out / "fig_stress_strain_curves_mild_steel_stainless_steel_304.png"
    # FEA contour
    im, dr = _canvas(1000, 330, "white")
    sc, ox, oy = 4.2, 70, 140
    lo, hi = 0.0, 184.0
    for px_ in range(int(200 * sc)):
        x = px_ / sc
        w = width_at(x)
        for py_ in range(int(-w / 2 * sc), int(w / 2 * sc) + 1):
            y = py_ / sc
            sig = F_KN * 1000 / (w * T_MM)
            if 55 <= x <= 95 or 105 <= x <= 145:
                xf = 75 if x < 100 else 125
                sig *= 1 + 0.15 * math.exp(-((x - xf) / 5.0) ** 2) * (abs(y) / (w / 2)) ** 3
            dr.point((ox + px_, oy + py_), fill=lib.jet((sig - lo) / (hi - lo)))
    top = [(ox + x * sc, oy - width_at(x) / 2 * sc) for x in lin(0, 200, 201)]
    bot = [(ox + x * sc, oy + width_at(x) / 2 * sc) for x in lin(200, 0, 201)]
    dr.line(top + bot + [top[0]], fill=(0, 0, 0), width=2)
    fb2 = lib.font(20, True)
    dr.text((250, 12), "Equivalent (von Mises) stress, mild steel, F = 6 kN", font=fb2, fill=(0, 0, 0))
    dr.text((ox, oy + 60), "Fixed support", font=fn, fill=(0, 0, 0))
    dr.text((ox + 150 * sc, oy + 60), "Tensile force 6 kN", font=fn, fill=(0, 0, 0))
    dr.text((ox + 62 * sc, oy - 95), "peak 184 MPa at shoulder", font=fn, fill=(180, 40, 40))
    lib.colorbar(dr, 920, 70, 22, 200, lo, hi, "MPa")
    im.save(out / "fig_ansys_von_mises_stress_contour_dogbone.png"); f["fea"] = out / "fig_ansys_von_mises_stress_contour_dogbone.png"
    # mesh convergence
    hs = [2.0, 1.5, 1.0, 0.75, 0.5, 0.4]
    pk = [171.0, 176.2, 180.1, 182.3, 183.6, 183.9]
    lib.plot_xy(out / "fig_mesh_convergence_peak_stress.png", "Mesh convergence at the shoulder", "Element size at shoulder (mm)",
                "Peak von Mises stress (MPa)", [dict(label="Peak stress", x=hs, y=pk, color=lib.GREEN, points=True),
                                                dict(x=hs, y=pk, color=lib.GREEN)], xlim=(0, 2.2), ylim=(160, 190))
    f["mesh"] = out / "fig_mesh_convergence_peak_stress.png"
    # setup schematic
    lib.blocks(out / "fig_utm_test_setup_schematic.png", "Tensile test set-up on the 100 kN UTM",
               {"fr": (40, 60, 230, 70, "Fixed upper crosshead\n+ 100 kN load cell"), "ug": (40, 190, 230, 60, "Upper wedge grip"),
                "sp": (40, 310, 230, 90, "Specimen\n(clip-on extensometer 50 mm)"), "lg": (40, 440, 230, 60, "Lower wedge grip"),
                "cr": (390, 440, 250, 60, "Moving crosshead\n(screw drive)"), "dq": (390, 190, 250, 80, "Data acquisition\nload + extension, 10 Hz"),
                "pc": (730, 190, 230, 80, "PC with test software\nstress-strain curve")},
               [("fr", "ug", ""), ("ug", "sp", ""), ("sp", "lg", ""), ("cr", "lg", "moves down"), ("fr", "dq", "load signal"),
                ("dq", "pc", "")], size=(1000, 540))
    f["setup"] = out / "fig_utm_test_setup_schematic.png"
    return f


def _canvas(w, h, bg="white"):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def _arrow(dr, p, q, col=(0, 0, 0)):
    dr.line([p, q], fill=col, width=2)
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    for s in (0, 1):
        t, u = (q, p)[s], (p, q)[s]
        ang = a + (math.pi if s else 0)
        dr.polygon([t, (t[0] - 10 * math.cos(ang - 0.35), t[1] - 10 * math.sin(ang - 0.35)),
                    (t[0] - 10 * math.cos(ang + 0.35), t[1] - 10 * math.sin(ang + 0.35))], fill=col)


def _dim_h(dr, x1, x2, y, text, f):
    _arrow(dr, (x1, y), (x2, y))
    dr.line([(x1, y - 8), (x1, y + 8)], fill=(0, 0, 0), width=1)
    dr.line([(x2, y - 8), (x2, y + 8)], fill=(0, 0, 0), width=1)
    dr.text(((x1 + x2) / 2 - f.getlength(text) / 2, y - 24), text, font=f, fill=(0, 0, 0))


def _dim_v(dr, x, y1, y2, text, f, off=0):
    _arrow(dr, (x, y1), (x, y2))
    dr.text((x - f.getlength(text) - 8, (y1 + y2) / 2 - 9), text, font=f, fill=(0, 0, 0))


def p1(base):
    d = base / "project" / "P1_tensile-test-and-FEA-of-dogbone-specimens"
    d.mkdir(parents=True, exist_ok=True)
    f = p1_figures(d)
    rows, stats = [], {}
    for grp, spec in (("Mild steel", MS_SPEC), ("Stainless steel 304", SS_SPEC)):
        ys, us, es = [], [], []
        for sid, w, t, sy, su, ef in spec:
            a = w * t
            rows.append((sid, f"{w:.2f}", f"{t:.2f}", f"{a:.2f}", f"{sy * a / 1000:.2f}", f"{su * a / 1000:.2f}", str(sy), str(su),
                         f"{ef * 100:.1f}"))
            ys.append(sy); us.append(su); es.append(ef * 100)
        stats[grp] = (sum(ys) / 3, sum(us) / 3, sum(es) / 3)
    mean_rows = [(g, f"{v[0]:.0f}", f"{v[1]:.0f}", f"{v[2]:.1f}") for g, v in stats.items()]
    ms_peak, ss_peak = 184.0, 184.0
    fea_rows = []
    for mat, E, nu, sy in (("Structural (mild) steel", 200.0, 0.30, 250.0), ("Stainless steel 304", 193.0, 0.29, 215.0)):
        tot = F_KN * 1000 / (E * 1000) * SUM_E
        gauge = F_KN * 1000 / A0 / (E * 1000) * GAUGE_L
        fea_rows.append((mat, f"{E:.0f}", f"{ms_peak:.0f}", f"{ms_peak / (E * 1000) * 1e3:.3f}e-3".replace("e-3", " x 10^-3"),
                         f"{tot:.4f}", f"{gauge:.4f}", f"{sy / ms_peak:.2f}"))
    blocks = [
        ("h1", "1. Abstract"),
        "Flat dog-bone tensile specimens of mild steel and AISI 304 stainless steel were designed to ASTM E8/E8M plate-type "
        "dimensions, tested to fracture on a 100 kN universal testing machine (UTM) and simulated in ANSYS Mechanical. The mean "
        f"measured yield strength was {stats['Mild steel'][0]:.0f} MPa for mild steel and {stats['Stainless steel 304'][0]:.0f} MPa for "
        f"stainless steel, and the mean tensile strength was {stats['Mild steel'][1]:.0f} MPa and {stats['Stainless steel 304'][1]:.0f} MPa. "
        "A 6 kN static simulation predicted a peak von Mises stress of 184 MPa at the shoulder of the specimen. The simulated "
        "elongation of the 50 mm gauge length agreed with the extensometer reading within 1.5 percent.",
        ("h1", "2. Background"),
        "A tensile test pulls a standard specimen at a controlled rate until it breaks. The load and the elongation are recorded and "
        "converted to engineering stress and strain, which gives the elastic modulus, yield strength, ultimate tensile strength and "
        "ductility of the material. Dog-bone (dumbbell) specimens are used because the wide ends are held by the grips while the "
        "narrow middle section, the gauge length, carries a uniform stress so that fracture occurs away from the grips. "
        "ASTM E8/E8M and ISO 6892-1 describe the specimen shapes, the test speeds and the reporting of results. "
        "Finite element analysis (FEA) divides the specimen into small elements and solves the stress field numerically; it is used "
        "to check the stress distribution around the shoulders, where the section changes.",
        ("h1", "3. Objectives"),
        ("b", ["Main objective: to determine and compare the tensile properties of mild steel and stainless steel 304 by "
               "experiment and by finite element simulation.",
               "To design a standard flat dog-bone specimen in SolidWorks that fractures inside the gauge length.",
               "To find the stress concentration at the shoulder and the factor of safety at a working load of 6 kN.",
               "To check how close the simulated elongation is to the measured one, so that the simulation can be trusted for "
               "later design work."]),
        ("h1", "4. Scope and deliverables"),
        "Deliverables were: the specimen drawing, six machined specimens (three per material), test records for six tests, "
        "the ANSYS model with a mesh convergence study, and this report. The work was done in the Materials Testing Laboratory "
        "and the CAD laboratory of the university between 13 September 2021 and 17 December 2021. Design of grips, "
        "fatigue and high-temperature tests were out of scope.",
        ("h1", "5. Literature review"),
        "I read ASTM E8/E8M (tension testing of metallic materials) for the specimen geometry, the gauge length and the test speed, "
        "and ISO 6892-1 for the definition of the 0.2 percent proof stress. I studied the tensile testing chapters of the textbooks "
        "Mechanics of Materials and Mechanical Metallurgy, and the ANSYS Mechanical help pages on stress concentration, mesh "
        "controls and convergence. I also read the UTM operating manual of the laboratory and the mill test certificates of the "
        "two plates. I learned how the yield point, the Luders plateau and necking appear on the curve, and why the stress at "
        "a shoulder is higher than the average stress in the gauge section.",
        ("h1", "6. Specimen design and parameters"),
        ("t", "Specimen dimensions chosen by me", ["Parameter", "Value", "Reason"],
         [("Overall length", "200 mm", "fits the UTM wedge grips with 50 mm held at each end"),
          ("Gauge length", "50 mm", "ASTM E8/E8M plate-type specimen"),
          ("Gauge width x thickness", "12.5 mm x 3 mm (37.5 mm2)", "plate thickness as supplied, so no machining of faces"),
          ("Grip width", "20 mm", "wider than the gauge so that the stress in the grips is only 60 percent of the gauge stress"),
          ("Shoulder radius", "12.5 mm", "large radius keeps the stress concentration factor near 1.15"),
          ("Test speed", "1.5 mm/min to yield, then 10 mm/min", "slow through yield for accurate proof stress, faster afterwards")],
         [4.0, 4.4, 8.0]),
        ("fig", str(f["dim"]), "Dimensioned drawing of the dog-bone specimen made in SolidWorks.",
         "Dimensioned drawing of a flat dog-bone tensile specimen, 200 mm long, 50 mm gauge length, 12.5 mm gauge width"),
        ("h1", "7. Materials"),
        ("t", "Materials and mill-certificate properties", ["Material", "Form", "E (GPa)", "Poisson ratio", "Yield (MPa)", "Used for"],
         [("Mild steel (structural grade)", "3 mm plate", "200", "0.30", "250 minimum", "specimens MS-1 to MS-3, FEA"),
          ("Stainless steel 304", "3 mm plate", "193", "0.29", "215 minimum", "specimens SS-1 to SS-3, FEA")],
         [3.6, 2.2, 1.7, 2.2, 2.6, 4.2]),
        ("h1", "8. CAD procedure in SolidWorks"),
        ("n", ["Sketch on the Front Plane: Centre Rectangle for the 20 mm grip end, then Line and Tangent Arc for the shoulder with "
               "Smart Dimension to fix 12.5 mm gauge width and R12.5.",
               "Mirror Entities about the centre line so that the half profile became a full symmetric profile.",
               "Extruded Boss/Base with a depth of 3 mm to make the solid plate-type specimen.",
               "Fillet check with Curvature display to confirm a smooth change at the shoulder (no kink).",
               "Mass Properties to check the volume (11,700 mm3) used later for the weight check.",
               "Save As STEP so that the geometry could be imported into ANSYS DesignModeler without rebuilding it."]),
        ("h1", "9. Experimental set-up and procedure"),
        ("fig", str(f["setup"]), "Tensile test set-up on the 100 kN universal testing machine.",
         "Schematic of the tensile test set-up: upper grip with load cell, specimen with extensometer, lower grip, moving crosshead"),
        "Six specimens were wire-cut and deburred in the workshop. The width and thickness of each were measured at three places "
        "with a vernier caliper and a micrometer, and the mean values were used for the area. The specimen was held in the wedge "
        "grips with 50 mm in each grip, a 50 mm clip-on extensometer was fitted, and the load cell was zeroed. The crosshead "
        "speed was 1.5 mm/min until the yield point and 10 mm/min until fracture. Load and extension were logged at 10 Hz. "
        "After fracture the two halves were fitted together and the final gauge length was measured to get the elongation.",
        ("h1", "10. Finite element set-up in ANSYS Mechanical"),
        ("b", ["Analysis type: Static Structural, linear elastic, geometry imported from the STEP file.",
               "Materials: structural steel (E = 200 GPa, Poisson ratio 0.30) and stainless steel 304 (E = 193 GPa, 0.29), one at a time "
               "for the whole part.",
               "Mesh: tetrahedral elements, 2 mm general size and a face sizing of 0.5 mm on the shoulder faces after the "
               "convergence study (about 41,000 elements).",
               "Boundary conditions: fixed support on one end face and a tensile force of 6 kN on the other end face. 6 kN was chosen "
               "so that the nominal gauge stress (160 MPa) stays below the yield strength.",
               "Outputs: equivalent (von Mises) stress, elastic strain, total deformation and factor of safety against yield."]),
        ("fig", str(f["mesh"]), "Peak shoulder stress against element size; the result changed by less than 0.2 percent below 0.5 mm.",
         "Line graph of peak von Mises stress against element size at the shoulder showing convergence to 184 MPa"),
        ("h1", "11. Results"),
        ("t", "Measured tensile test results of the six specimens",
         ["Specimen", "Width (mm)", "Thickness (mm)", "Area (mm2)", "Yield load (kN)", "Max load (kN)", "Yield (MPa)", "UTS (MPa)",
          "Elongation (%)"], rows, [1.7, 1.7, 1.9, 1.7, 2.0, 2.0, 1.7, 1.7, 2.0]),
        ("t", "Mean values", ["Material", "Yield strength (MPa)", "Tensile strength (MPa)", "Elongation at fracture (%)"], mean_rows,
         [5.0, 3.6, 3.8, 4.0]),
        ("fig", str(f["ss"]), "Engineering stress-strain curves of one mild steel and one stainless steel specimen.",
         "Stress-strain curves: mild steel with yield plateau near 305 MPa and stainless steel 304 with smooth yielding near 285 MPa"),
        ("t", "FEA results at 6 kN", ["Material", "E (GPa)", "Peak von Mises (MPa)", "Peak elastic strain", "Total deformation (mm)",
                                      "Gauge elongation (mm)", "Factor of safety"], fea_rows, [3.4, 1.4, 2.4, 2.8, 2.6, 2.4, 2.0]),
        ("fig", str(f["fea"]), "Von Mises stress at 6 kN: 100 MPa in the grips, 160 MPa in the gauge section, 184 MPa peak at the shoulder.",
         "ANSYS von Mises stress contour on the dog-bone specimen with the highest stress at the shoulder"),
        "The nominal stress in the gauge section was 160 MPa and the peak at the shoulder 184 MPa, so the stress concentration "
        "factor was 1.15. The measured elastic modulus from the extensometer slope was 201 GPa for mild steel and 191 GPa for "
        "stainless steel, within 1.0 percent of the handbook values used in ANSYS. At 6 kN the extensometer read 0.0395 mm "
        "for mild steel and the simulation gave 0.0400 mm for the same 50 mm gauge length.",
        ("h1", "12. Technical problems and solutions"),
        ("n", ["Specimen slipping in the grips. In the first test (a trial specimen) the specimen slipped 4 mm at 9 kN and the "
               "load dropped, so the curve was useless. The effect was negative: one specimen and half a day were lost. I checked "
               "the grip faces and found they were worn smooth, and the specimen had only 35 mm inside the grips. The cause was the worn "
               "serrations and the short grip length. We fitted new serrated inserts, lengthened the grip end of the specimen to "
               "50 mm in my CAD drawing, and the following six tests had no slip.",
               "Simulation and experiment disagreed on stiffness. My first comparison used the crosshead displacement and gave an "
               "apparent modulus of 168 GPa against 200 GPa in ANSYS, a 16 percent error. I traced it to the compliance of the machine "
               "frame and the grips, which is included when the displacement of the crosshead is used. We repeated the test with the "
               "50 mm clip-on extensometer, and the modulus became 201 GPa. After that the elongation agreed within 1.5 percent.",
               "Coarse mesh gave a low peak stress. With a 2 mm mesh at the shoulder the peak stress was 171 MPa, 7 percent below the "
               "final value, so the factor of safety looked better than it is. I refined the shoulder mesh step by step to 0.5 mm "
               "until the change was below 0.2 percent."]),
        ("h1", "13. Individual contribution (my part)"),
        "I designed the specimen drawing and the 3D model in SolidWorks, and I chose the dimensions in section 6. I prepared the "
        "ANSYS model: I imported the geometry, assigned the materials, made the mesh and ran the convergence study, applied the "
        "boundary conditions and read the von Mises stress, strain, deformation and factor of safety. I used the quarter "
        "symmetry of the plate to save solving time. This let me use a finer shoulder mesh within the 4 GB limit of the "
        "laboratory computers. I also built a simple 3D-printed alignment guide so that the specimens were centred in the grips "
        "and not bent. I took part in the tests as the second operator, analysed the load-extension data in Excel and plotted "
        "the curves, and wrote sections 5 to 12 of the report. Kiran Mocksmith machined the specimens and Noor Samplestein "
        "ran the UTM as the main operator.",
        ("h1", "14. Team organisation"),
        "We were three students working under Dr. Imogen Placeholder. We held a 30 minute meeting every Tuesday and listed the "
        "tasks, the owner and the date in a shared task sheet. Kiran took machining, Noor the testing and I took design and "
        "simulation. I reported progress to the supervisor in two review meetings (week 5 and week 10) and the supervisor "
        "approved the specimen drawing before machining. A shared lab logbook recorded every test.",
        ("h1", "15. Codes and standards"),
        ("b", ["ASTM E8/E8M: specimen geometry, gauge length and speed of testing.",
               "ISO 6892-1: definition of the 0.2 percent proof stress and calculation of the elastic modulus.",
               "ISO 2768-1 (medium class): general tolerances on the specimen drawing."]),
        ("h1", "16. Conclusion and learning"),
        f"Mild steel showed a yield of about {stats['Mild steel'][0]:.0f} MPa with a yield plateau, and stainless steel about "
        f"{stats['Stainless steel 304'][0]:.0f} MPa with a much higher elongation of about {stats['Stainless steel 304'][2]:.0f} percent. "
        "The simulation reproduced the stiffness and the stress concentration at the shoulder. I learned to check the test method "
        "before trusting a comparison, to run a mesh convergence study and to work to a task sheet with a team.",
    ]
    lib.report_docx(d / "P1_tensile_test_and_FEA_course_project_report.docx",
                    "Tensile Testing and Finite Element Verification of Mild Steel and Stainless Steel Dog-Bone Specimens",
                    ["Course project: Finite Element Analysis (ME701) with Materials Testing Laboratory",
                     f"Institution: Faculty of Engineering, {UNI}, Riverbend, Sampleland",
                     f"Team: {NAME}, Kiran Mocksmith, Noor Samplestein (3 students). Supervisor: {SUPERVISOR}",
                     "Duration: 13 September 2021 to 17 December 2021 (about 3 months)"], blocks,
                    footer="Synthetic test document - invented client, not real work")
    # raw data log
    pts = [(0, 0.0), (1, 0.0066), (2, 0.0132), (3, 0.0198), (4, 0.0264), (5, 0.0329), (6, 0.0395), (8, 0.0527), (10, 0.0658),
           (11.0, 0.0724), (11.46, 0.0754)]
    log = ["TENSILE TEST LOG - mild steel specimen MS-1 (invented data, synthetic test document)",
           "Date of test: 25 October 2021, Materials Testing Laboratory, 100 kN UTM, wedge grips with new serrated inserts",
           "Operators: Noor Samplestein (main), Test Client Alpha (second operator, data logging)",
           f"Measured section: width 12.48 mm, thickness 3.02 mm, area {12.48 * 3.02:.2f} mm2, gauge length 50.0 mm",
           "Extensometer: clip-on, 50 mm; crosshead speed 1.5 mm/min up to yield, 10 mm/min after yield", "",
           "Load (kN)   Extensometer (mm)", "-" * 34]
    log += [f"{a:8.1f}    {b:10.4f}" for a, b in pts]
    log += ["", f"Yield (0.2 percent offset, upper yield read from the curve): 304 MPa = {304 * 12.48 * 3.02 / 1000:.2f} kN",
            f"Maximum load: 443 MPa = {443 * 12.48 * 3.02 / 1000:.2f} kN", "Fracture inside the gauge length, 11 mm from the centre mark. Final gauge length 62.4 mm "
            "(elongation 24.8 percent).", "Test 1 (trial specimen, 3 mm plate offcut) discarded: slip in grips at 9 kN."]
    (d / "P1_tensile_test_raw_data_log_MS-1.txt").write_text("\n".join(log) + "\n", encoding="ascii")
    return {"ms_mean": stats["Mild steel"], "ss_mean": stats["Stainless steel 304"]}


# ================================================================= P2: solar water heating design (solo design, medium)
def p2_numbers():
    n = {}
    n["students"], n["lpd"], n["t_hot"] = 40, 25, 55.0
    n["vol"] = n["students"] * n["lpd"]  # litres per day
    n["t_cold_dec"] = 16.0
    n["q_dec"] = n["vol"] * 4.186 * (n["t_hot"] - n["t_cold_dec"]) / 3600  # kWh per day
    n["h_dec"] = 4.2
    n["eta"] = 0.45
    n["f_target"] = 0.65
    n["area_req"] = n["f_target"] * n["q_dec"] / (n["h_dec"] * n["eta"])
    n["n_col"], n["a_col"] = 8, 2.0
    n["area"] = n["n_col"] * n["a_col"]
    n["f_dec"] = n["area"] * n["h_dec"] * n["eta"] / n["q_dec"]
    # tank
    D, Ht, k, tt = 0.9, 1.6, 0.025, 0.05
    surf = math.pi * D * Ht + 2 * math.pi * D * D / 4
    n["tank_area"], n["tank_loss_w"] = surf, k / tt * surf * (n["t_hot"] - 20)
    n["tank_loss_kwh"] = n["tank_loss_w"] * 24 / 1000
    # pipe
    m = 0.02 * n["area"]
    n["m_flow"] = m
    di = 0.025
    v = (m / 988.0) / (math.pi * di * di / 4)
    nu = 0.554e-6
    re = v * di / nu
    f = 0.316 / re ** 0.25
    L = 60.0
    hf = f * L / di * v * v / (2 * 9.81)
    hmin = 0.5 * 12 * v * v / (2 * 9.81)  # 12 fittings, K=0.5 average
    n.update(v=v, re=re, f=f, hf=hf, hmin=hmin, head=hf + hmin + 0.6 + 0.9, q_pump=m / 988.0)
    n["pump_w"] = 988 * 9.81 * n["q_pump"] * (n["head"] * 1.2) / 0.30
    # stagnation
    eta0, a1, a2, G, Ta = 0.76, 3.9, 0.012, 1000.0, 35.0
    dT = (-a1 + math.sqrt(a1 * a1 + 4 * a2 * eta0 * G)) / (2 * a2)
    n["t_stag"] = Ta + dT
    # night cooling
    dTn = 85 - 22
    n["night_w_m2"] = a1 * dTn + a2 * dTn ** 2
    n["night_kw"] = n["night_w_m2"] * n["area"] / 1000
    n["night_hours"] = (1000 * 4.186 * (85 - 60) / 3600) / n["night_kw"]
    # monthly
    H = [4.4, 5.0, 5.7, 6.0, 5.9, 5.2, 4.4, 4.5, 4.7, 5.1, 4.8, 4.2]
    Tc = [16, 17, 20, 24, 27, 29, 29, 28, 27, 24, 20, 16]
    days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    eta_m = [0.45, 0.46, 0.48, 0.50, 0.50, 0.49, 0.45, 0.46, 0.47, 0.49, 0.47, 0.45]
    load, sol = [], []
    for h, tc, d_, e in zip(H, Tc, days, eta_m):
        q = n["vol"] * 4.186 * (n["t_hot"] - tc) / 3600
        s = min(0.85 * q, n["area"] * h * e)  # assumption: at most 85 percent of a month's load, cloudy days and hourly mismatch
        load.append(q * d_); sol.append(s * d_)
    n.update(H=H, load=load, sol=sol, load_y=sum(load), sol_y=sum(sol), f_year=sum(sol) / sum(load))
    cost = [("Flat-plate collectors, 8 x 2.0 m2", 8 * 520), ("Storage tank 1,000 litre with 50 mm PUF insulation", 900),
            ("Copper piping, fittings and insulation", 650), ("Circulation pump, differential controller and sensors", 480),
            ("Roof support frame (galvanised angle)", 540), ("Expansion vessel, relief valve and air vents", 210),
            ("Installation and commissioning", 800)]
    n["cost"] = cost
    n["cost_total"] = sum(c for _, c in cost)
    n["tariff"] = 0.12
    n["saving"] = n["sol_y"] * n["tariff"]
    n["payback"] = n["cost_total"] / n["saving"]
    return n


def p2(base):
    d = base / "project" / "P2_solar-water-heating-system-design"
    d.mkdir(parents=True, exist_ok=True)
    n = p2_numbers()
    mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    lib.bars(d / "fig_solar_monthly_hot_water_load_and_solar_yield.png", "Monthly hot water load and solar contribution (kWh)",
             "Energy (kWh per month)", mon, [("Load", [round(x) for x in n["load"]], lib.GREY),
                                              ("Solar yield", [round(x) for x in n["sol"]], lib.ORANGE)])
    lib.blocks(d / "fig_solar_water_heating_system_schematic.png", "Pumped solar water heating system for the hostel",
               {"c1": (40, 60, 220, 80, "Collector bank A\n4 x 2.0 m2"), "c2": (40, 200, 220, 80, "Collector bank B\n4 x 2.0 m2"),
                "pu": (380, 130, 190, 80, "Circulation pump\n+ DT controller"),
                "tk": (680, 90, 260, 150, "1,000 L storage tank\nelectric back-up 9 kW\nrelief valve 6 bar"),
                "ld": (680, 330, 260, 80, "Hostel hot water\nusers (55 deg C)"), "ex": (380, 330, 190, 80, "Expansion vessel\n12 L")},
               [("c1", "pu", "hot"), ("c2", "pu", "hot"), ("pu", "tk", "to tank"), ("tk", "ld", "supply"), ("ex", "pu", "")],
               size=(1000, 460))
    # reverse return flow distribution
    idx = list(range(1, 5))
    direct = [100, 93.5, 87.0, 82.0]
    rev = [100, 99.2, 98.4, 97.6]
    lib.plot_xy(d / "fig_solar_collector_flow_distribution_direct_vs_reverse_return.png",
                "Flow through each collector in a bank of four (percent of collector 1)", "Collector number (nearest to pump = 1)",
                "Relative flow (percent)", [dict(label="Direct return", x=idx, y=direct, color=lib.RED, points=True),
                                            dict(x=idx, y=direct, color=lib.RED),
                                            dict(label="Reverse return", x=idx, y=rev, color=lib.GREEN, points=True),
                                            dict(x=idx, y=rev, color=lib.GREEN)], xlim=(0.8, 4.2), ylim=(70, 105))
    lib.plot_xy(d / "fig_solar_cumulative_savings_payback.png", "Cumulative savings against system cost", "Years", "Currency units (CU)",
                [dict(label="Cumulative saving", x=list(range(0, 11)), y=[n["saving"] * y for y in range(0, 11)], color=lib.NAVY),
                 dict(label=f"System cost {n['cost_total']:,}", x=[0, 10], y=[n["cost_total"]] * 2, color=lib.RED, dash=True)],
                xlim=(0, 10))
    cost_rows = [(a, f"{b:,}") for a, b in n["cost"]] + [("Total", f"{n['cost_total']:,}")]
    month_rows = [(m_, f"{h:.1f}", f"{l:,.0f}", f"{s:,.0f}", f"{100 * s / l:.0f}") for m_, h, l, s in zip(mon, n["H"], n["load"], n["sol"])]
    blocks = [
        ("h1", "1. Summary"),
        f"A pumped, flat-plate solar water heating system was designed for a student hostel of {n['students']} students that needs "
        f"{n['vol']:,} litres of hot water per day at {n['t_hot']:.0f} deg C. The design uses {n['n_col']} collectors of {n['a_col']:.1f} m2 "
        f"({n['area']:.0f} m2 in total) and a 1,000 litre insulated storage tank with an electric back-up heater. The system supplies "
        f"{100 * n['f_year']:.0f} percent of the yearly hot water energy of {n['load_y']:,.0f} kWh and pays back its cost of "
        f"{n['cost_total']:,} currency units (CU) in {n['payback']:.1f} years.",
        ("h1", "2. Background and need"),
        "The hostel heats water in six electric storage heaters, which use a large share of the building's electricity and fail "
        "often in winter. The hostel warden asked the department for a study of a solar alternative as part of the Renewable Energy "
        "Systems course. The site is at latitude 28 degrees north with a clear-sky winter. Collectors face south at a 30 degree "
        "tilt on the flat concrete roof of the three-storey hostel block.",
        ("h1", "3. Objectives"),
        ("b", ["Main objective: to design a solar water heating system that meets at least 65 percent of the winter hot water demand of "
               "the hostel.",
               "To size the collectors, tank, pipes and pump from the demand and the solar data of the site.",
               "To design a roof frame and pipe layout that deliver equal flow to every collector.",
               "To estimate the cost, the yearly electricity saved and the payback period."]),
        ("h1", "4. Design inputs"),
        ("t", "Inputs used for sizing", ["Input", "Value", "Source"],
         [("Number of students", "40", "hostel record given by the warden"),
          ("Hot water per student", "25 litres per day at 55 deg C", "hostel record, checked against the ASHRAE service hot water guide"),
          ("Cold water temperature", "16 deg C in December, 29 deg C in June", "water supply office data"),
          ("Solar radiation on tilted plane", "4.2 kWh/m2/day in December (lowest month)", "meteorological office monthly data"),
          ("Collector data", "efficiency intercept 0.76, loss coefficients 3.9 W/m2K and 0.012 W/m2K2", "data sheet, tested to ISO 9806"),
          ("Electricity tariff", "0.12 CU per kWh", "hostel electricity bill")], [4.6, 6.0, 5.4]),
        ("h1", "5. Design calculations"),
        ("h2", "5.1 Hot water energy demand"),
        f"The daily hot water volume is {n['students']} x {n['lpd']} = {n['vol']:,} litres. The energy needed in December is "
        f"Q = m x cp x (T_hot - T_cold) = {n['vol']:,} x 4.186 x ({n['t_hot']:.0f} - {n['t_cold_dec']:.0f}) / 3600 = {n['q_dec']:.1f} kWh per day.",
        ("h2", "5.2 Collector area"),
        f"I took a design solar fraction of {n['f_target']:.0%} in December, the month with the least sun. With a daily system "
        f"efficiency of {n['eta']:.2f} the required area is A = f x Q / (H x eta) = {n['f_target']} x {n['q_dec']:.1f} / ({n['h_dec']} x {n['eta']}) = "
        f"{n['area_req']:.1f} m2. I selected {n['n_col']} collectors of {n['a_col']:.1f} m2, which is {n['area']:.0f} m2 and gives a December solar "
        f"fraction of {n['f_dec']:.0%}.",
        ("h2", "5.3 Storage tank"),
        f"A 1,000 litre tank holds one day of hot water. With 50 mm polyurethane foam (k = 0.025 W/mK) the tank surface of "
        f"{n['tank_area']:.2f} m2 loses {n['tank_loss_w']:.0f} W when the water is 55 deg C and the room 20 deg C, which is "
        f"{n['tank_loss_kwh']:.1f} kWh per day. This is 5 percent of the daily demand and was accepted.",
        ("h2", "5.4 Flow rate, pipe size and pump"),
        f"The design flow is 0.02 kg/s per m2 of collector, so m = 0.02 x {n['area']:.0f} = {n['m_flow']:.2f} kg/s ({n['q_pump'] * 3600:.2f} m3/h). "
        f"In a 25 mm internal diameter copper pipe the velocity is {n['v']:.2f} m/s and the Reynolds number {n['re']:,.0f}, so the flow is "
        f"turbulent and the Blasius friction factor is {n['f']:.4f}. For an equivalent pipe length of 60 m the friction loss is "
        f"{n['hf']:.2f} m of water, the fittings add {n['hmin']:.2f} m, the collectors 0.6 m and the tank connection and control valve 0.9 m. "
        f"With a 20 percent margin the pump must give {n['q_pump'] * 1000:.2f} litres/s at {1.2 * n['head']:.1f} m head, which needs "
        f"{n['pump_w']:.0f} W of electrical power at 30 percent pump efficiency. I selected a 90 W circulation pump.",
        ("h2", "5.5 Monthly performance"),
        "For each month the solar yield is the collector area x the radiation H x the system efficiency (0.45 in winter up to 0.50 in "
        "spring). I limited the yield to 85 percent of the monthly load, because of cloudy days and the mismatch between the sun hours and "
        "the hours of use (my own assumption, kept on the safe side).",
        ("t", "Monthly load and solar yield", ["Month", "H (kWh/m2/day)", "Load (kWh)", "Solar yield (kWh)", "Solar fraction (%)"], month_rows,
         [2.0, 3.2, 3.0, 3.6, 3.6]),
        ("fig", str(d / "fig_solar_monthly_hot_water_load_and_solar_yield.png"), "Monthly hot water energy demand and the energy supplied by the collectors.",
         "Bar chart of monthly hot water load and solar yield, with the largest gap in December and January"),
        ("fig", str(d / "fig_solar_water_heating_system_schematic.png"), "Schematic of the designed solar water heating system.",
         "Block diagram: two collector banks, circulation pump, 1000 litre tank, expansion vessel and hostel supply"),
        ("h1", "6. Technical problems and solutions"),
        ("n", ["Unequal flow through the collectors. In my first layout the two banks of four collectors used a direct-return header. "
               "The calculation showed that the flow in the collector farthest from the pump was only 82 percent of the first one, "
               "so that collector would run hotter and lose more heat, which reduces the output of the bank. I found the cause in "
               "the different pipe length and pressure drop of the parallel paths. I changed the layout to a reverse-return "
               "(Tichelmann) header so that every path has the same length. The flow difference fell to 2.4 percent.",
               f"Stagnation in summer. When the hostel is empty in the summer holidays the collectors keep heating a full tank. The "
               f"estimated stagnation temperature was {n['t_stag']:.0f} deg C at 1,000 W/m2 and 35 deg C ambient, which would raise the system pressure "
               "and could discharge the relief valve. I researched solutions in the collector data sheet and the ISO 4126-1 relief valve "
               "rules, and then sized a 12 litre expansion vessel and a 6 bar relief valve for the tank and added a night cooling "
               "routine (see creative work)."]),
        ("h1", "7. My own idea: night cooling routine"),
        f"I proposed to use the collectors as a radiator at night. When the tank is above 75 deg C, the differential controller starts the pump "
        f"after sunset until the tank falls below 65 deg C. At 85 deg C tank and 22 deg C ambient the collectors lose about {n['night_w_m2']:.0f} W/m2, "
        f"which is {n['night_kw']:.1f} kW for the array. A 1,000 litre tank cools from 85 to 60 deg C in about {n['night_hours']:.1f} hours, so the "
        "tank is ready for the next day and the stagnation risk and the relief valve discharge are reduced without any extra equipment.",
        ("h1", "8. Roof frame"),
        "I designed the roof support frame in SolidWorks with 50 mm x 50 mm x 5 mm galvanised angles at 30 degree tilt. I checked "
        "the row spacing so that the collectors do not shade each other at 10:00 am on 21 December, and a wind pressure of "
        "1.2 kPa was used to size the bolts and the concrete anchors. The drawings are listed at the end of the report.",
        ("h1", "9. Cost and payback"),
        ("t", "Estimated cost", ["Item", "Cost (CU)"], cost_rows, [11.0, 4.0]),
        f"The system supplies {n['sol_y']:,.0f} kWh a year, which at 0.12 CU per kWh saves {n['saving']:,.0f} CU a year. The simple payback is "
        f"{n['cost_total']:,} / {n['saving']:,.0f} = {n['payback']:.1f} years.",
        ("fig", str(d / "fig_solar_cumulative_savings_payback.png"), "Cumulative saving of the solar system against its installed cost.",
         "Line graph of cumulative savings rising towards the system cost over ten years"),
        ("h1", "10. Individual work and supervision"),
        f"This was an individual design project. I did the whole work myself: the data collection from the warden and the "
        f"meteorological office, the calculations in Microsoft Excel, the monthly simulation in MATLAB, the roof frame in "
        f"SolidWorks and the report. Prof. Walter Sampleby reviewed my sizing at two meetings (week 4 and week 9) and "
        f"asked me to check the flow distribution and the summer case, which led to problems 1 and 2 above.",
        ("h1", "11. Codes and standards used"),
        ("b", ["ISO 9806: test method and efficiency parameters of the solar thermal collector (data sheet values).",
               "ISO 4126-1: sizing and setting of the safety (relief) valve.",
               "ASHRAE Handbook, HVAC Applications, service hot water chapter: daily hot water use per person."]),
        ("h1", "12. Conclusion and what I learned"),
        "The system meets the target of 65 percent of the winter demand and about "
        f"{100 * n['f_year']:.0f} percent of the whole year. I learned to build a design from the user's data, to check the unequal "
        "flow in parallel pipes and to think about the worst season and not only the average.",
    ]
    lib.report_docx(d / "P2_solar_water_heating_design_report.docx", "Design of a Solar Water Heating System for a 40-Student Hostel",
                    ["Course mini project: Renewable Energy Systems (elective), individual work",
                     f"Institution: Faculty of Engineering, {UNI}, Riverbend, Sampleland",
                     f"Student: {NAME}. Supervisor: Prof. Walter Sampleby",
                     "Duration: 10 January 2022 to 8 April 2022 (about 3 months)"], blocks,
                    footer="Synthetic test document - invented client, not real work")
    # calculation sheet as PDF
    pdf = lib.Pdf(footer="Calculation sheet - synthetic test document")
    pdf.para("SOLAR WATER HEATING SYSTEM - CALCULATION SHEET (hostel, 40 students)", 13, True)
    pdf.para(f"Prepared by {NAME}, Renewable Energy Systems mini project, March 2022. Checked at supervisor review 2.", 9)
    pdf.report([
        ("h2", "A. Demand"), ("t", "Demand", ["Item", "Formula", "Result"],
                             [("Volume per day", "40 x 25", f"{n['vol']} litres"),
                              ("Energy, December", "V x 4.186 x (55 - 16) / 3600", f"{n['q_dec']:.1f} kWh/day"),
                              ("Energy, year (monthly sum)", "sum over 12 months", f"{n['load_y']:,.0f} kWh")], [150, 215, 130]),
        ("h2", "B. Collector area"),
        ("t", "Collector sizing", ["Item", "Formula", "Result"],
         [("Required area", "0.65 x Q / (4.2 x 0.45)", f"{n['area_req']:.1f} m2"), ("Selected", "8 x 2.0", f"{n['area']:.0f} m2"),
          ("December solar fraction", "A x H x eta / Q", f"{n['f_dec']:.0%}"),
          ("Yearly solar fraction", "monthly sum", f"{n['f_year']:.0%}")], [150, 215, 130]),
        ("h2", "C. Hydraulics"),
        ("t", "Pipe and pump", ["Item", "Formula", "Result"],
         [("Flow", "0.02 x 16", f"{n['m_flow']:.2f} kg/s"), ("Velocity (25 mm ID)", "Q / A", f"{n['v']:.2f} m/s"),
          ("Reynolds number", "v d / nu", f"{n['re']:,.0f}"), ("Friction factor", "0.316 / Re^0.25", f"{n['f']:.4f}"),
          ("Friction head, 60 m", "f L/d v2/2g", f"{n['hf']:.2f} m"), ("Pump head with 20% margin", "sum x 1.2", f"{1.2 * n['head']:.1f} m"),
          ("Pump electrical power", "rho g Q H / 0.30", f"{n['pump_w']:.0f} W")], [150, 215, 130]),
        ("h2", "D. Stagnation and night cooling"),
        ("t", "Safety checks", ["Item", "Formula", "Result"],
         [("Stagnation temperature", "eta0 G = a1 dT + a2 dT2, 35 deg C ambient", f"{n['t_stag']:.0f} deg C"),
          ("Night loss, tank 85 deg C", "a1 dT + a2 dT2, dT = 63 K", f"{n['night_w_m2']:.0f} W/m2"),
          ("Night cooling time 85 to 60 deg C", "Q tank / array loss", f"{n['night_hours']:.1f} h")], [150, 215, 130]),
        ("note", "All values are invented for this synthetic test client."),
    ])
    pdf.save(d / "P2_solar_water_heating_calculation_sheet.pdf")
    return n


# ================================================================= P3: final-year project, team build, large
def p3_numbers():
    n = {}
    D, di, ds, p, rpm = 0.060, 0.030, 0.036, 0.050, 1440 / 25.0
    n.update(D=D, d_feed=di, d_end=ds, pitch=p, rpm=rpm)
    n["swept"] = math.pi / 4 * (D * D - di * di)
    n["thru"] = n["swept"] * p * rpm * 60 * 120 * 0.6  # kg/h (bulk density 120, fill 0.6)
    n["ratio"] = (D * D - di * di) / (D * D - ds * ds)
    P_die, d_die = 25e6, 0.040
    n["F"] = P_die * math.pi / 4 * d_die ** 2
    rm = (D + ds) / 4
    dm = (D + ds) / 2
    lam = math.atan(p / (math.pi * dm))
    phi = math.atan(0.2)
    n["lam"], n["phi"] = math.degrees(lam), math.degrees(phi)
    n["T"] = n["F"] * rm * math.tan(lam + phi)
    n["P_screw"] = n["T"] * 2 * math.pi * rpm / 60 / 1000
    n["P_in"] = n["P_screw"] / 0.80
    Td = 1.5 * n["T"]
    M = 25.0
    Te = math.sqrt((1.5 * M * 1000) ** 2 + (Td * 1000) ** 2)
    tau = 0.30 * 380 * 0.75
    n["d_shaft_req"] = (16 * Te / (math.pi * tau)) ** (1 / 3)
    n["Td"], n["tau"] = Td, tau
    fr, fa = 1.2, n["F"] / 1000
    n["fa"] = fa
    n["bear"] = []
    for name, C, Y in (("32208", 74.0, 1.6), ("32308", 102.0, 1.7)):
        Pb = 0.4 * fr + Y * fa
        L10 = (C / Pb) ** (10 / 3)
        n["bear"].append((name, C, Pb, L10, L10 * 1e6 / (60 * rpm)))
    n["heater_kw"] = 26 / 3600 * 1.5 * (90 - 30)
    return n


def p3(base):
    d = base / "project" / "P3_rice-husk-briquette-press-final-year-project"
    d.mkdir(parents=True, exist_ok=True)
    n = p3_numbers()
    runs = [(1, 14, 28, 27.1, 2.9, 421, "briquette crumbled, no heater"), (2, 14, 28, 26.8, 3.0, 433, "crumbled"),
            (3, 10, 70, 25.6, 3.1, 655, "cracks at ends"), (4, 10, 80, 25.2, 3.2, 712, "acceptable"),
            (5, 10, 90, 24.9, 3.3, 778, "good surface"), (6, 10, 90, 24.7, 3.3, 784, "good surface"),
            (7, 9, 90, 24.6, 3.3, 790, "good surface"), (8, 9, 90, 24.8, 3.2, 781, "good surface"),
            (9, 11, 90, 24.5, 3.4, 760, "good surface"), (10, 10, 95, 24.4, 3.4, 775, "slight burn marks")]
    final = [r for r in runs if r[0] >= 5]
    avg_t = sum(r[3] for r in final) / len(final)
    avg_d = sum(r[5] for r in final) / len(final)
    avg_p = sum(r[4] for r in final) / len(final)
    n["avg_t"], n["avg_d"], n["avg_p"] = avg_t, avg_d, avg_p
    lib.plot_xy(d / "fig_briquette_density_vs_die_temperature_test_runs.png", "Briquette density against die temperature",
                "Die temperature (deg C)", "Briquette density (kg/m3)",
                [dict(label="Test runs", x=[r[2] for r in runs], y=[r[5] for r in runs], color=lib.NAVY, points=True)],
                xlim=(20, 100), ylim=(300, 900), hlines=(700,))
    lib.bars(d / "fig_bearing_life_comparison_L10h.png", "Calculated bearing life L10h (hours) under 31.4 kN thrust", "Life (hours)",
             ["32208 taper", "32308 taper"], [("L10h", [round(n["bear"][0][4]), round(n["bear"][1][4])], lib.TEAL)])
    lib.blocks(d / "fig_briquette_press_layout_block_diagram.png", "Rice-husk briquette press: drive and material path",
               {"hp": (30, 60, 200, 80, "Hopper\n(rice husk, 10% moisture)"), "sc": (300, 60, 220, 80, "Tapered screw\n60 mm flight, root 30 to 36"),
                "dz": (590, 60, 200, 80, "Heated split die\n40 mm bore, 90 deg C"), "br": (840, 60, 130, 80, "Briquette"),
                "mo": (30, 260, 200, 80, "Motor 3.7 kW\n1440 rpm"), "gb": (300, 260, 220, 80, "Worm gearbox 25:1\n57.6 rpm"),
                "bg": (590, 260, 200, 80, "Thrust bearing 32308\n+ support bearing"), "fr": (840, 260, 130, 80, "Welded frame")},
               [("hp", "sc", "husk"), ("sc", "dz", "compressed"), ("dz", "br", ""), ("mo", "gb", ""), ("gb", "sc", "torque"),
                ("sc", "bg", "thrust")], size=(1000, 400))
    # gantt
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1000, 420), "white")
    dr = ImageDraw.Draw(im)
    f, fb = lib.font(16), lib.font(22, True)
    dr.text((250, 12), "Project schedule (Oct 2021 - May 2022, 8 months)", font=fb, fill=(0, 0, 0))
    tasks = [("Literature and requirements", 0, 1), ("Design and calculations", 1, 3.5), ("Design review and drawings", 3, 4.5),
             ("Procurement", 4, 5.5), ("Fabrication and assembly", 4.5, 6.5), ("Testing and heater fix", 6, 7.5), ("Report and viva", 7, 8)]
    for i, (t, a, b) in enumerate(tasks):
        y = 70 + i * 44
        dr.text((20, y + 6), t, font=f, fill=(0, 0, 0))
        dr.rectangle([300 + a * 85, y, 300 + b * 85, y + 28], fill=lib.NAVY)
    for m in range(9):
        dr.line([(300 + m * 85, 62), (300 + m * 85, 385)], fill=(220, 220, 220))
        dr.text((296 + m * 85, 392), f"M{m}", font=f, fill=(0, 0, 0))
    im.save(d / "fig_project_schedule_gantt.png")
    bear_rows = [("6208 deep groove ball", "C0 = 17.8 kN static", "Axial load 31.4 kN is higher than the static rating, so not usable", "rejected"),
                 ("32208 tapered roller", f"C = {n['bear'][0][1]:.0f} kN", f"P = {n['bear'][0][2]:.1f} kN, L10 = {n['bear'][0][3]:.2f} million rev = {n['bear'][0][4]:,.0f} h", "below 2,000 h target"),
                 ("32308 tapered roller", f"C = {n['bear'][1][1]:.0f} kN", f"P = {n['bear'][1][2]:.1f} kN, L10 = {n['bear'][1][3]:.2f} million rev = {n['bear'][1][4]:,.0f} h", "selected")]
    blocks = [
        ("h1", "Abstract"),
        "A screw-type press that turns rice husk into solid briquettes was designed, fabricated and tested by a team of four "
        f"students. The press has a {n['D'] * 1000:.0f} mm tapered screw turning at {n['rpm']:.1f} rpm, a {n['P_in']:.1f} kW design power "
        f"(3.7 kW motor selected) and a heated split die. In ten test runs it produced briquettes at {avg_t:.1f} kg/h with a density "
        f"of {avg_d:.0f} kg/m3, which is about {avg_d / 110:.1f} times the density of the loose husk.",
        ("h1", "1. Introduction and background"),
        "Rice husk is a by-product of rice milling. It is bulky, with a density near 110 kg/m3, so it is costly to move and is "
        "often burned in the open. Densifying it into briquettes makes a solid fuel that can be stored and sold. A screw press forces the "
        "husk through a heated die; the pressure and the heat soften the natural lignin of the husk and bind the particles. "
        "The project was the Final Year Project (Project I in semester 7, Project II in semester 8) of the Department of "
        "Mechanical Engineering at Riverbend University of Technology. It started from a request of a local rice mill that wanted a "
        "low-cost press for its own husk.",
        ("h1", "2. Objectives"),
        ("b", ["Main objective: to design, fabricate and test a low-cost screw press that makes briquettes from rice husk at "
               "25 kg/h.",
               "To design the screw, shaft and bearings for a die pressure of 25 MPa.",
               "To make briquettes of density at least 700 kg/m3 that keep their shape.",
               "To keep the total cost of materials and parts below 1,400 CU."]),
        ("h1", "3. Scope and team"),
        "Deliverables: the design calculations, the set of manufacturing drawings, a working press built in the university workshop "
        "and a test report. The team had four students under Dr. Imogen Placeholder, with Mr. Sam Workshop (workshop instructor) as "
        "co-supervisor. The work ran from 4 October 2021 to 27 May 2022 (8 months).",
        ("t", "Team roles", ["Member", "Responsibility"],
         [(NAME, "Design lead: screw, shaft, bearings, drive selection, all manufacturing drawings, design calculations"),
          ("Ravi Examplar", "Frame, hopper and guard fabrication and welding"),
          ("Sita Mockerson", "Die, heater and temperature control"),
          ("Tomas Fakeley", "Instrumentation, test planning and data analysis")], [4.0, 12.0]),
        ("h1", "4. Design calculations (by Test Client Alpha)"),
        ("h2", "4.1 Screw capacity"),
        f"Flight diameter D = {n['D'] * 1000:.0f} mm, root diameter 30 mm at the feed rising to 36 mm at the discharge, pitch {n['pitch'] * 1000:.0f} mm. The "
        f"free area at the feed is pi/4 x (D2 - d2) = {n['swept'] * 1e6:,.0f} mm2. With a bulk density of 120 kg/m3, a fill factor of 0.6 "
        f"and a screw speed of {n['rpm']:.1f} rpm the throughput is {n['thru']:.1f} kg/h, which meets the 25 kg/h target. The geometric "
        f"compression ratio of the taper is {n['ratio']:.2f}.",
        ("h2", "4.2 Axial force, torque and power"),
        f"For a die bore of 40 mm and a die pressure of 25 MPa the axial force is F = {n['F'] / 1000:.1f} kN. At the discharge end the lead angle is "
        f"{n['lam']:.1f} degrees and the friction angle (mu = 0.2) is {n['phi']:.1f} degrees, so the torque is "
        f"T = F x r x tan(lead + friction) = {n['F'] / 1000:.1f} kN x 24 mm x tan({n['lam'] + n['phi']:.1f} deg) = {n['T']:.0f} N m. The screw power is "
        f"{n['P_screw']:.2f} kW, and with a worm gearbox efficiency of 0.80 the motor must give {n['P_in']:.1f} kW. I selected a 3.7 kW, "
        f"4-pole (1440 rpm) motor and a 25:1 worm gearbox.",
        ("h2", "4.3 Shaft diameter"),
        f"The design torque is 1.5 x {n['T']:.0f} = {n['Td']:.0f} N m (shock factor 1.5) with a bending moment of 25 N m from the weight of the "
        f"screw. For EN8 (C45) steel with yield strength 380 MPa, the allowable shear stress is 0.30 x 380 = 114 MPa, reduced by 25 percent "
        f"for the keyway to {n['tau']:.1f} MPa. The ASME shaft equation gives d = {n['d_shaft_req']:.1f} mm, so I adopted a 40 mm shaft. "
        "The shaft fits are 40 k6 for the bearings and 40 H7 for the screw hub (ISO 286-1).",
        ("h2", "4.4 Bearing selection"),
        ("t", "Bearing options for 31.4 kN axial thrust at 57.6 rpm, target life 2,000 h",
         ["Bearing", "Rating", "Check", "Result"], bear_rows, [3.8, 3.0, 6.6, 2.6]),
        ("fig", str(d / "fig_bearing_life_comparison_L10h.png"), "Calculated life of the two tapered roller options against the 2,000 h target (the 6208 ball bearing is not shown: its static rating was exceeded).",
         "Bar chart of calculated bearing life in hours for the 32208 bearing (about 1,000 h) and the 32308 bearing (about 2,400 h)"),
        ("h2", "4.5 Die heating"),
        f"Heating 26 kg/h of husk (specific heat 1.5 kJ/kgK) from 30 to 90 deg C needs about {n['heater_kw']:.2f} kW. Two 500 W band heaters "
        "with a PID controller were used (Sita Mockerson).",
        ("fig", str(d / "fig_briquette_press_layout_block_diagram.png"), "Drive and material path of the press.",
         "Block diagram of the briquette press showing hopper, tapered screw, heated die, motor, gearbox and thrust bearing"),
        ("h1", "5. Fabrication"),
        "Parts were made in the university workshop: the screw was turned from a 65 mm EN8 bar on the lathe and the flights were "
        "milled; the frame was welded from 50 mm x 50 mm x 5 mm angle; the die was made from mild steel and split in two halves "
        "with a taper. Ravi Examplar welded the frame and I checked every part against my drawings with a vernier caliper "
        "before assembly. The general tolerance on the drawings is ISO 2768-1 medium, and a guard over the rotating parts "
        "follows ISO 14120.",
        ("h1", "6. Testing and results"),
        "Ten runs were made. Moisture was measured with a moisture meter, die temperature with a thermocouple, motor power with a "
        "clamp meter and density by weighing and measuring 5 briquettes of each run.",
        ("t", "Test runs", ["Run", "Husk moisture (%)", "Die temp (deg C)", "Throughput (kg/h)", "Power (kW)", "Density (kg/m3)", "Remark"],
         [(str(r[0]), str(r[1]), str(r[2]), f"{r[3]}", f"{r[4]}", str(r[5]), r[6]) for r in runs], [1.2, 2.4, 2.4, 2.6, 1.8, 2.4, 3.6]),
        ("fig", str(d / "fig_briquette_density_vs_die_temperature_test_runs.png"), "Density of the briquettes against die temperature for the ten runs.",
         "Scatter plot of briquette density against die temperature with the 700 kg/m3 target line"),
        f"From run 5 on (moisture 9 to 11 percent and die at 90 to 95 deg C) the average throughput was {avg_t:.1f} kg/h, the average motor power "
        f"{avg_p:.1f} kW and the average density {avg_d:.0f} kg/m3. All target values were met. The total cost was 1,310 CU.",
        ("h1", "7. Technical problems and solutions"),
        ("n", ["Bearing selection. At the design review in week 12 my supervisor asked about the axial load on the 6208 deep groove ball bearing "
               "I had selected for the screw shaft. I checked and found a thrust of 31.4 kN against a static rating of 17.8 kN, so "
               "the bearing would fail early and the screw shaft could move into the die. I calculated the life of a 32208 "
               f"tapered roller bearing ({n['bear'][0][4]:,.0f} hours, below the 2,000 hour target) and then a 32308, which gave "
               f"{n['bear'][1][4]:,.0f} hours. We "
               "ordered the 32308 and moved the shaft shoulder to suit it. After the change the shaft ran for the test period "
               "without heating or noise.",
               "Crumbling briquettes. In the first two runs the briquettes had only about 420 kg/m3 density and broke by hand. This "
               "wasted two runs. I looked at the husk moisture (14 percent) and the die temperature (28 deg C, no heater). The binder of the husk (lignin) "
               "only softens when it is hot and dry enough. We dried the husk in the sun to 10 percent, fitted two 500 W band heaters "
               "to the die and, from run 5, held 90 deg C. The density rose to 778 kg/m3."]),
        ("h1", "8. Improvements made by me"),
        "I proposed a screw root that grows from 30 to 36 mm so that the husk is compressed gradually, which keeps the torque lower than "
        "a screw with a sudden change. I also made the die in two halves so that it can be opened and cleaned in 5 minutes when a "
        "blockage occurs. A plain solid die would have needed to be driven out with a press.",
        ("h1", "9. Team management"),
        "We met every Monday at 3 pm for 45 minutes. I wrote the weekly task list with the owner, the date and the status, and "
        "the team kept it up to date in a shared sheet and a project logbook. The supervisor reviewed the project at the "
        "proposal (week 2), design review (week 12), mid-term and final presentations. I assigned the drawings and the "
        "order of fabrication to the other three members on the basis of their skills, checked their work against the drawings, "
        "and negotiated the workshop time with Mr. Sam Workshop. Purchases were kept within the 1,400 CU budget and recorded in "
        "the cost table.",
        ("fig", str(d / "fig_project_schedule_gantt.png"), "Project schedule of the final year project.", "Gantt chart of the eight month project schedule"),
        ("h1", "10. Codes and standards"),
        ("b", ["ISO 281: dynamic load rating and rating life of the tapered roller bearing.",
               "ISO 286-1: limits and fits for the shaft and the bearing seats.",
               "ISO 2768-1: general tolerances on the manufacturing drawings.",
               "ISO 12100 and ISO 14120: risk assessment and the guard over the rotating screw and belt-free drive."]),
        ("h1", "11. Conclusion and what I learned"),
        "The press meets the capacity, density and cost targets. I learned that a design must be checked for the load in every "
        "direction (the axial load decided the bearing), to read the supervisor's questions as a chance to find an error early, and "
        "to organise four people so that fabrication ran in parallel.",
    ]
    pdf = lib.Pdf(footer="Final year project report - synthetic test document (invented client)")
    pdf.para("DESIGN, FABRICATION AND TESTING OF A SCREW-TYPE RICE-HUSK BRIQUETTE PRESS", 15, True)
    for m in ["Final Year Project (Project I and Project II), Department of Mechanical Engineering",
              f"Institution: Faculty of Engineering, {UNI}, Riverbend, Sampleland",
              f"Team: {NAME}, Ravi Examplar, Sita Mockerson, Tomas Fakeley (4 students). Supervisor: {SUPERVISOR}",
              "Duration: 4 October 2021 to 27 May 2022 (8 months)"]:
        pdf.para(m, 9.5, gap=1)
    pdf.y -= 8
    pdf.report(blocks)
    pdf.save(d / "P3_final_year_project_report_rice_husk_briquette_press.pdf")
    log = ["PROJECT LOGBOOK EXTRACT - rice husk briquette press (synthetic test document)", "Kept by the team, entries by Test Client Alpha for design work", "",
           "Week 2  (15 Oct 2021): proposal approved. Targets fixed: 25 kg/h, density >= 700 kg/m3, cost <= 1,400 CU.",
           "Week 6  (12 Nov 2021): screw and drive calculations finished. Motor 3.7 kW and gearbox 25:1 chosen. Drawings 1 to 6 started.",
           "Week 12 (24 Dec 2021): design review with supervisor. Axial load on bearing questioned. Bearing recalculated: 32308 chosen.",
           "Week 16 (21 Jan 2022): orders placed: motor, gearbox, bearings 32308, band heaters. Total ordered 842 CU.",
           "Week 20 (18 Feb 2022): screw turned and milled in workshop. Checked against drawing 3: all diameters within H7/k6.",
           "Week 24 (18 Mar 2022): frame welded and assembled. Guard fitted over the coupling.",
           "Week 28 (15 Apr 2022): runs 1 and 2: briquettes crumble. Husk moisture 14 percent, die 28 deg C.",
           "Week 29 (22 Apr 2022): husk dried to 10 percent, heaters fitted. Run 5: density 778 kg/m3.",
           "Week 32 (13 May 2022): runs 6 to 10 done. Final cost 1,310 CU. Report drafted.",
           "Week 33 (27 May 2022): final presentation and viva."]
    (d / "P3_project_logbook_extract.txt").write_text("\n".join(log) + "\n", encoding="ascii")
    return n


# ================================================================= documents: transcript, resume, details, about
def build(root):
    base = Path(root) / FOLDER
    if base.exists():
        shutil.rmtree(base)
    for sub in ("transcript", "resume", "project"):
        (base / sub).mkdir(parents=True)
    t = dict(uni=UNI, address="University Road, Riverbend, Sampleland", office="Office of the Controller of Examinations",
             student=NAME, student_id="RUT-18-0417", faculty="Faculty of Engineering", program=PROGRAM, level="Bachelor",
             start_year=2018, end_year=2022, semesters={n: (PERIODS[n], CURRICULUM[n]) for n in CURRICULUM}, seed="alpha",
             issue="14 July 2022", controller="Dr. Test Controller", extra=["Medium of instruction: English. Mode: full time. 8 semesters."],
             seal_name="RIVERBEND UNIV", code="ME")
    tr = lib.transcript_pdf(base / "transcript" / "A_transcript_Riverbend-University.pdf", t)
    cv = dict(
        name=NAME, contact=["alpha.test@sample-mail.example", "+00 555 0101", "Riverbend, Sampleland"],
        summary="Mechanical engineering graduate with a strong base in machine design, heat transfer and finite element analysis. "
                "Completed a tensile testing and simulation project, a solar water heating design and a team-built final year "
                "machine. Looking for a graduate mechanical engineer role in design or thermal systems.",
        education=[(f"{PROGRAM}, {UNI}, 2018 - 2022", f"Eight semesters, cumulative GPA {tr['cgpa']:.2f} / 4.00. Final year project: design and "
                                                    "fabrication of a rice-husk briquette press (team of four).")],
        employment=[], projects=[
            ("Tensile Testing and Finite Element Verification of Mild Steel and Stainless Steel Dog-Bone Specimens",
             "Academic course project in Finite Element Analysis (team of 3, September to December 2021). Designed the specimen in "
             "SolidWorks, ran the ANSYS simulation and compared it with UTM test results."),
            ("Design of a Solar Water Heating System for a 40-Student Hostel",
             "Academic individual project in Renewable Energy Systems (January to April 2022). Sized collectors, tank, pipes and pump, "
             "and estimated cost and payback."),
            ("Design, Fabrication and Testing of a Screw-Type Rice-Husk Briquette Press",
             "Academic final year project (team of 4, October 2021 to May 2022). Design lead for the screw, shaft, bearings and drawings.")],
        software=["SolidWorks", "AutoCAD", "ANSYS Mechanical", "MATLAB", "Microsoft Excel", "Microsoft Project"],
        skills=["Machine design", "Finite element analysis", "Heat transfer and solar thermal calculation", "Tensile testing",
                "Technical drawing and tolerancing", "Technical report writing", "Teamwork and task planning"],
        extra=[("Industrial training", ["Six weeks of industrial training at a textile mill maintenance workshop (July to August 2021): observed "
                                         "preventive maintenance of ring spinning machines and helped record bearing temperatures. No design work."]),
               ("Short course", ["3D CAD modelling short course, Riverbend Skills Centre, 40 hours."])],
        languages=["English (fluent)", "National language of Sampleland (native)"])
    lib.cv_docx(base / "resume" / "A_resume_Test-Client-Alpha.docx", cv)
    info1 = p1(base)
    n2 = p2(base)
    n3 = p3(base)
    (base / "details_box.txt").write_text(
        "Details for the 'details' box of the New report screen (client code SAMPLE-A):\n\n"
        "Target occupation: Mechanical Engineer. I finished my bachelor in mid 2022 and have not worked as an engineer yet, so all my "
        "projects are university projects. Project 1 (tensile test and FEA) was a team of 3. Project 2 (solar water heating) was "
        "my own individual project. Project 3 (briquette press) was a team of 4 and I was the design lead. I did the design, "
        "calculation and CAD parts myself in every project. The other team members did the machining, test operation and "
        "heater work that I mention in the reports.\n", encoding="ascii")
    (base / "ABOUT.md").write_text(_about(tr, info1, n2, n3), encoding="ascii")
    return base


def expected_profile():
    """What a perfect extraction of the files should return (same shape as extract.build_profile). Used by verify.py."""
    subs = [{"semester": n, "name": nm, "credit": str(cr), "grade": "A"} for n, rows in CURRICULUM.items() for nm, cr in rows]
    return {"education": [{"university": UNI, "level": "bachelor", "faculty": "Faculty of Engineering", "program": PROGRAM,
                           "start_year": 2018, "end_year": 2022, "total_semesters": 8,
                           "credit_hours": str(sum(cr for rows in CURRICULUM.values() for _, cr in rows)), "subjects": subs}],
            "cv": {"employment": [], "education_claimed": [f"{PROGRAM}, {UNI}, 2018 - 2022"]}, "letters": []}


def _about(tr, i1, n2, n3):
    return f"""# Client A - {NAME} (code {CODE})
**Type:** fresh graduate, academic projects only, no employer letter. All people, firms and numbers are invented.

## What is in this folder (4 upload slots)
| Slot | File | Notes |
|---|---|---|
| Transcript | `transcript/A_transcript_Riverbend-University.pdf` | {UNI}, {PROGRAM}, 2018-2022, 8 semesters, {tr['credits']} credit hours, CGPA {tr['cgpa']:.2f}. 3 pages with a text layer. |
| Resume | `resume/A_resume_Test-Client-Alpha.docx` | Education claim matches the transcript (same university and years). No employment (only a 6-week training note). |
| Letter | none | A fresh graduate has no employer. G9 only applies to work CEs, so no letter is needed. |
| Project | `project/P1...`, `P2...`, `P3...` | One folder per project. Each has a report, figures (PNG) and, for some, a data log or calculation sheet. |
| Details box | `details_box.txt` | Paste into the details box. |

## Expected projects (3 real projects, so no transcript-only filler)
| CE | Project | Kind / scope / solo | Source | Linked transcript subject (last 3 semesters = 6, 7, 8) |
|---|---|---|---|---|
| 1 | Tensile test + FEA of dog-bone specimens | research (lab + simulation) / small / team of 3 | academic, own file | Finite Element Analysis (sem 7) |
| 2 | Solar water heating system for a 40-student hostel | design / medium / solo | academic, own file | Renewable Energy Systems (sem 8) |
| 3 | Rice-husk briquette press (final year project) | build / large / team of 4 | academic, own file | Project II (Final Year Project) (sem 8) |

## Key facts to check that the drafts never invent or change
**P1 tensile / FEA** (docx, 3 months, Sep-Dec 2021, supervisor {SUPERVISOR}): specimen 200 mm long, 50 mm gauge, 12.5 x 3 mm, R12.5;
mean yield mild steel {i1['ms_mean'][0]:.0f} MPa, stainless 304 {i1['ss_mean'][0]:.0f} MPa; 6 kN FEA, peak von Mises 184 MPa, Kt 1.15;
problems: grip slip (fixed with serrated inserts and 50 mm grip length), crosshead vs extensometer (168 vs 201 GPa), coarse mesh (171 vs 184 MPa).
Creative work: quarter symmetry model and a 3D-printed alignment guide. Standards: ASTM E8/E8M, ISO 6892-1, ISO 2768-1.

**P2 solar water heating** (docx + PDF calculation sheet, Jan-Apr 2022, solo): 40 students x 25 L at 55 deg C = {n2['vol']} L/day; December demand
{n2['q_dec']:.1f} kWh/day; {n2['n_col']} collectors x 2 m2 = {n2['area']:.0f} m2; yearly solar fraction {100 * n2['f_year']:.0f} percent; cost {n2['cost_total']:,} CU;
payback {n2['payback']:.1f} years; stagnation {n2['t_stag']:.0f} deg C; night cooling {n2['night_hours']:.1f} h. Problems: unequal flow (82 percent, fixed by reverse return),
summer stagnation. Creative work: night cooling routine. Standards: ISO 9806, ISO 4126-1, ASHRAE service hot water.

**P3 briquette press** (PDF + logbook txt, Oct 2021 - May 2022, team of 4, I am design lead): screw 60 mm, 57.6 rpm, {n3['thru']:.1f} kg/h theoretical, axial force {n3['F'] / 1000:.1f} kN,
torque {n3['T']:.0f} N m, 3.7 kW motor, 40 mm shaft, bearing 32308 (L10h {n3['bear'][1][4]:,.0f} h; 32208 gave {n3['bear'][0][4]:,.0f} h); test result {n3['avg_t']:.1f} kg/h at {n3['avg_d']:.0f} kg/m3 average (runs 5 to 10); cost 1,310 CU.
Problems: bearing thrust (6208 rejected), crumbling briquettes (moisture 14 percent, no heater). Creative work: tapered root and split die.
Standards: ISO 281, ISO 286-1, ISO 2768-1, ISO 12100, ISO 14120.

## What a correct run should show
- Document check: no errors and no warnings (no letters are uploaded, so no letter checks run). Education years and university match.
- Project picker: the 3 projects above. All are tied to a subject in semesters 6-8.
- Figures: standalone PNG files have descriptive names. The same pictures are also inside the docx files with alt text and captions.
- Per CE: only facts from these files. Anything not written here (for example a supervisor name for P3 meetings other than those listed) must stay `[MISSING: ...]`.
"""
