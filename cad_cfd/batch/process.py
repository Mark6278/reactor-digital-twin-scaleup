import argparse, math, os, shutil, trimesh
from cad_cfd.batch.utils import run_cmd, write_case_files, box_blockmesh, snappy_dict
from process_scaleup.batch_isotherm import create_sample_batch_excel, run_batch_isotherm_suite
from process_scaleup.plant_scaleup import water_properties, run_batch_plant_scaleup
from process_scaleup.rtd_analyzer import analyze_rtd_from_excel
from reporting.generate_datasheet import generate_engineering_datasheet

def _write_stl(fp, name, mesh, idxs):
    fp.write(f"solid {name}\n")
    for idx, (norm, tri) in enumerate(zip(mesh.face_normals, mesh.triangles)):
        if idx not in idxs:
            continue
        nx, ny, nz = norm
        p1, p2, p3 = tri
        fp.write(f"  facet normal {nx:.6e} {ny:.6e} {nz:.6e}\n    outer loop\n")
        for vx, vy, vz in (p1, p2, p3):
            fp.write(f"      vertex {vx:.6e} {vy:.6e} {vz:.6e}\n")
        fp.write("    endloop\n  endfacet\n")
    fp.write(f"endsolid {name}\n")

def main():
    p = argparse.ArgumentParser()
    for k, d in [("D",0.15),("H",0.20),("rpm",300.0),("C0",50.0),("target-removal",90.0),("Q-plant",10.0),("impeller-ratio",0.35),("clearance-ratio",0.25),("Q",0.0),("temp-C",25.0),("end-time",600),("elec-cost",0.12)]: p.add_argument(f"--{k}", type=float, default=d)
    p.add_argument("--batch-excel", default="data/sample_batch.xlsx"); p.add_argument("--rtd-excel", default=None); p.add_argument("--currency", default="EUR"); p.add_argument("--skip-cfd", action="store_true"); p.add_argument("--id", default="batch_run_optimized")
    a = p.parse_args()

    out, case = f"results/{a.id}", f"results/{a.id}/run"; os.makedirs(f"{case}/constant/triSurface", exist_ok=True)
    if not os.path.exists(a.batch_excel): create_sample_batch_excel(a.batch_excel)
    bres = run_batch_isotherm_suite(a.batch_excel, out_plot=f"{out}/batch_isotherms_kinetics.png")
    qmax, kl = bres["Langmuir_qmax_mg_g"], bres["Langmuir_KL_L_mg"]
    qe2, k2 = bres.get("PSO_qe_mg_g", qmax), bres.get("PSO_k2_g_mg_min", 0.05)
    rem = min(max(a.target_removal/100, 0.05), 0.98); tc = min(max((rem/(1-rem))/max(k2*qe2, 1e-4), 10.0), 240.0)
    plant = run_batch_plant_scaleup(a.Q_plant, a.C0, qmax, kl, a.target_removal, tc, electricity_cost=a.elec_cost, currency=a.currency); plant["C0_mg_L"] = a.C0

    if not a.skip_cfd and shutil.which("blockMesh"):
        Rt, Di = a.D/2, a.D*a.impeller_ratio; Ri, Ci_low, Ci_high = Di/2, a.H*a.clearance_ratio, a.H*0.60
        bw, bt = a.D/12, max(a.D*0.015, 0.002); bl_l, bl_h, bl_t = Di*0.25, Di*0.20, max(Di*0.03, 0.0015)
        
        cyl = trimesh.creation.cylinder(radius=Rt, height=a.H, sections=48); cyl.apply_translation((0,0,a.H/2))
        parts = [cyl] + [trimesh.creation.box(extents=(bw,bt,a.H*0.95)).apply_translation((Rt-bw/2,0,a.H*0.5)).apply_transform(trimesh.transformations.rotation_matrix(k*math.pi/2,(0,0,1))) for k in range(4)]
        tm = trimesh.util.concatenate(parts); tm.fix_normals()
        top_f = {i for i, ((cx, cy, cz), (nx, ny, nz)) in enumerate(zip(tm.triangles_center, tm.face_normals)) if cz > a.H - 1e-4 and nz > 0.9}
        with open(f"{case}/constant/triSurface/tank_baffles.stl", "w") as fp: _write_stl(fp, "topSurface", tm, top_f); _write_stl(fp, "tankWalls", tm, {i for i in range(len(tm.faces)) if i not in top_f})

        # Generate dual-staged 45-degree pitched-blade turbines
        sh = trimesh.creation.cylinder(radius=max(Di*0.08,0.004), height=a.H*0.95, sections=24); sh.apply_translation((0,0,a.H*0.52))
        ip_parts = [sh, trimesh.creation.cylinder(radius=Ri*0.65, height=max(Di*0.04,0.002), sections=32).apply_translation((0,0,Ci_low)), trimesh.creation.cylinder(radius=Ri*0.65, height=max(Di*0.04,0.002), sections=32).apply_translation((0,0,Ci_high))]
        for z_c, sign in [(Ci_low, 1), (Ci_high, -1)]:
            for k in range(4):
                b = trimesh.creation.box(extents=(bl_l, bl_t, bl_h)).apply_transform(trimesh.transformations.rotation_matrix(sign*math.pi/4, (1,0,0)))
                ip_parts.append(b.apply_translation((Ri-bl_l/2, 0, z_c)).apply_transform(trimesh.transformations.rotation_matrix(k*math.pi/2, (0,0,1))))
        trimesh.util.concatenate(ip_parts).export(f"{case}/constant/triSurface/impeller.stl")

        files = {
            "reactor.foam": "", "system/blockMeshDict": box_blockmesh(Rt*1.15, Rt*1.15, -0.01, a.H+0.01, 16, 16, 20),
            "system/snappyHexMeshDict": snappy_dict('tank_baffles { type triSurfaceMesh; file "tank_baffles.stl"; } impeller { type triSurfaceMesh; file "impeller.stl"; }', 'tank_baffles { level (1 2); regions { topSurface { level (1 1); patchInfo { type patch; } } tankWalls { level (1 2); patchInfo { type wall; } } } } impeller { level (2 2); patchInfo { type wall; } }', (Rt*0.5, 0.0, a.H*0.5)),
            "system/topoSetDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object topoSetDict; }}\nactions ({{ name impellerCellSet; type cellSet; action new; source cylinderToCell; sourceInfo {{ p1 (0 0 {max(0.0,Ci_low-bl_h*1.5):.4f}); p2 (0 0 {min(a.H,Ci_high+bl_h*1.5):.4f}); radius {Ri*1.30:.4f}; }} }} {{ name impellerMRFZone; type cellZoneSet; action new; source setToCellZone; sourceInfo {{ set impellerCellSet; }} }});\n",
            "constant/MRFProperties": f"FoamFile {{ version 2.0; format ascii; class dictionary; object MRFProperties; }}\nMRF1 {{ cellZone impellerMRFZone; active yes; nonRotatingPatches (tank_baffles_tankWalls tank_baffles_topSurface); origin (0 0 {Ci_low:.4f}); axis (0 0 1); omega {(2*math.pi*a.rpm)/60:.4f}; }}\n",
            "constant/physicalProperties": f"FoamFile {{ version 2.0; format ascii; class dictionary; object physicalProperties; }}\nviscosityModel constant;\nnu {water_properties(a.temp_C)[1]/water_properties(a.temp_C)[0]:.6e};\n",
            "constant/momentumTransport": "FoamFile { version 2.0; format ascii; class dictionary; object momentumTransport; }\nsimulationType RAS;\nRAS { model kEpsilon; turbulence on; printCoeffs on; }\n",
            "0/U": "FoamFile { version 2.0; format ascii; class volVectorField; object U; }\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\nboundaryField { tank_baffles_tankWalls { type noSlip; } impeller { type movingWallVelocity; value uniform (0 0 0); } tank_baffles_topSurface { type slip; } outerWall { type slip; } }\n",
            "0/p": "FoamFile { version 2.0; format ascii; class volScalarField; object p; }\ndimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\nboundaryField { tank_baffles_tankWalls { type zeroGradient; } impeller { type zeroGradient; } tank_baffles_topSurface { type fixedValue; value uniform 0; } outerWall { type zeroGradient; } }\n",
            "system/fvSchemes": "FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }\nddtSchemes { default steadyState; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; div(phi,U) bounded Gauss upwind; div(phi,k) bounded Gauss upwind; div(phi,epsilon) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }\nlaplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n",
            "system/fvSolution": "FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }\nsolvers { p { solver GAMG; tolerance 1e-06; relTol 0.1; smoother GaussSeidel; } pFinal { solver GAMG; tolerance 1e-06; relTol 0; smoother GaussSeidel; } U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.1; } UFinal { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0; } k { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.1; } kFinal { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0; } epsilon { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.1; } epsilonFinal { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0; } }\nSIMPLE { nNonOrthogonalCorrectors 2; consistent no; pRefCell 0; pRefValue 0; residualControl { p 1e-7; U 1e-7; k 1e-7; epsilon 1e-7; } }\nrelaxationFactors { fields { p 0.1; } equations { U 0.3; k 0.3; epsilon 0.3; } }\n",
            "system/controlDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object controlDict; }}\napplication foamRun; solver incompressibleFluid; startFrom startTime; startTime 0; stopAt endTime; endTime {int(a.end_time)}; deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 0; writeFormat ascii; writePrecision 6; writeCompression off; timeFormat general; timePrecision 6; runTimeModifiable true;\n",
        }
        for fn, dim, val, bc in [("k","[0 2 -2 0 0 0 0]","1e-3","kqRWallFunction"),("epsilon","[0 2 -3 0 0 0 0]","1e-4","epsilonWallFunction"),("nut","[0 2 -1 0 0 0 0]","1e-5","nutkWallFunction")]:
            files[f"0/{fn}"] = f"FoamFile {{ version 2.0; format ascii; class volScalarField; object {fn}; }}\ndimensions {dim};\ninternalField uniform {val};\nboundaryField {{ tank_baffles_tankWalls {{ type {bc}; value uniform {val}; }} impeller {{ type {bc}; value uniform {val}; }} tank_baffles_topSurface {{ type zeroGradient; }} outerWall {{ type zeroGradient; }} }}\n"
        write_case_files(case, files); write_case_files(case, {"system/decomposeParDict": "FoamFile { version 2.0; format ascii; class dictionary; object decomposeParDict; }\nnumberOfSubdomains 4;\nmethod scotch;\n"})
        for cmd in ("blockMesh", "snappyHexMesh -overwrite", "topoSet", "decomposePar -force", "mpirun --oversubscribe -np 4 foamRun -solver incompressibleFluid -parallel", "reconstructPar"): run_cmd(cmd, case)

    geom = {"D_cm":a.D*100,"H_cm":a.H*100,"Z_cm":a.H*100,"V_mL":math.pi*(a.D/2)**2*a.H*1e6,"bulk_density":0.0,"porosity":1.0,"Q_mL_min":0.0,"ebct_min":tc,"U_inlet":0.0,"U0":0.0,"temp_C":a.temp_C}
    rtd_plot = f"{out}/rtd_analysis.png"; rtd = analyze_rtd_from_excel(a.rtd_excel, (math.pi*(a.D/2)**2*a.H)*1e6, a.Q, L_m=a.H, out_plot=rtd_plot) if (a.rtd_excel and a.Q > 0 and os.path.exists(a.rtd_excel)) else None
    generate_engineering_datasheet("batch", geom, rtd_res=rtd, batch_res=bres, plant_res=plant, run_id=a.id, rtd_plot=rtd_plot, breakthrough_plot=f"{out}/batch_isotherms_kinetics.png", out_md=f"{out}/Engineering_Design_Report.md", out_pdf=f"{out}/Engineering_Design_Report.pdf")

if __name__ == '__main__':
    main()