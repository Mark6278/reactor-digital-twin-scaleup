import argparse, glob, math, os, shutil
from cad_cfd.fixed_bed.utils import run_cmd, write_case_files, box_blockmesh, snappy_dict, write_column_stl
from process_scaleup.breakthrough_suite import run_breakthrough_suite
from process_scaleup.rtd_analyzer import analyze_rtd_from_excel
from process_scaleup.plant_scaleup import water_properties, run_plant_scaleup
from process_scaleup.optimizer import run_aspect_ratio_optimization
from reporting.generate_datasheet import generate_engineering_datasheet

def main():
    p = argparse.ArgumentParser()
    for k, d in [("D",0.03),("H",0.40),("Z",0.20),("dp",0.8),("porosity",0.40),("mass",70.0),("Q",50.0),("C0",50.0),("Q-plant",10.0),("temp-C",20.0),("end-time",600),("elec-cost",0.12)]: p.add_argument(f"--{k}", type=float, default=d)
    p.add_argument("--excel", default="data/sample_breakthrough.xlsx"); p.add_argument("--rtd-excel", default="data/sample_rtd.xlsx")
    p.add_argument("--flow-direction", choices=["upflow", "downflow"], default="downflow"); p.add_argument("--currency", default="EUR"); p.add_argument("--skip-cfd", action="store_true"); p.add_argument("--id", default="fixed_bed_downflow")
    a = p.parse_args()

    out, case = f"results/{a.id}", f"results/{a.id}/run"; os.makedirs(out, exist_ok=True)
    R, Qs, dpm = a.D/2, (a.Q/60)*1e-6, a.dp*1e-3; area = math.pi*R**2; U0, Uin = Qs/area, Qs/(math.pi*0.003**2)
    Vm3 = area*a.Z; ebct = (Vm3/Qs)/60; rhob = (a.mass/1000)/Vm3; rho, mu, _ = water_properties(a.temp_C); z0, z1 = (a.H-a.Z)/2, (a.H+a.Z)/2
    dp_erg = ((150*mu*U0/dpm**2)*((1-a.porosity)**2/a.porosity**3) + (1.75*rho*U0**2/dpm)*((1-a.porosity)/a.porosity**3))*a.Z
    dp_cfd = None

    if not a.skip_cfd and shutil.which("blockMesh"):
        write_column_stl(R, a.H, f"{case}/constant/triSurface/reactor_column.stl")
        dc, fc = (150*(1-a.porosity)**2)/(dpm**2*a.porosity**3), (3.5*(1-a.porosity))/(dpm*a.porosity**3)
        
        # Attribution dynamique des patchs d'entrée/sortie physiques selon le sens de l'écoulement
        if a.flow_direction == "upflow":
            inlet_patch = "reactor_column_inlet"
            outlet_patch = "reactor_column_outlet"
            p_boundary = (
                "    reactor_column_inlet { type zeroGradient; }\n"
                "    reactor_column_outlet { type fixedValue; value uniform 0; }\n"
            )
        else: # downflow
            inlet_patch = "reactor_column_outlet"
            outlet_patch = "reactor_column_inlet"
            p_boundary = (
                "    reactor_column_outlet { type zeroGradient; }\n"
                "    reactor_column_inlet { type fixedValue; value uniform 0; }\n"
            )

        write_case_files(case, {
            "reactor.foam": "", "system/blockMeshDict": box_blockmesh(R+0.005, R+0.005, -0.05, a.H+0.05, 14, 14, 42),
            "system/snappyHexMeshDict": snappy_dict('reactor_column { type triSurfaceMesh; file "reactor_column.stl"; }', 'reactor_column { level (1 2); regions { inlet { level (2 2); patchInfo { type patch; } } outlet { level (2 2); patchInfo { type patch; } } walls { level (2 2); patchInfo { type wall; } } } }', (0, 0, a.H*0.5)),
            "system/topoSetDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object topoSetDict; }}\nactions ({{ name packedBedCellSet; type cellSet; action new; source cylinderToCell; sourceInfo {{ p1 (0 0 {z0:.4f}); p2 (0 0 {z1:.4f}); radius {R:.4f}; }} }} {{ name packedBedZone; type cellZoneSet; action new; source setToCellZone; sourceInfo {{ set packedBedCellSet; }} }});\n",
            "system/setFieldsDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object setFieldsDict; }}\ndefaultFieldValues (volScalarFieldValue bed_zone 0);\nregions (cylinderToCell {{ p1 (0 0 {z0:.4f}); p2 (0 0 {z1:.4f}); radius {R:.4f}; fieldValues (volScalarFieldValue bed_zone 1); }});\n",
            "constant/fvModels": f"FoamFile {{ version 2.0; format ascii; class dictionary; object fvModels; }}\nporosity1 {{ type porosityForce; active yes; porosityForceCoeffs {{ selectionMode cellZone; cellZone packedBedZone; type DarcyForchheimer; d ({dc:.4e} {dc:.4e} {dc:.4e}); f ({fc:.4e} {fc:.4e} {fc:.4e}); coordinateSystem {{ type cartesian; origin (0 0 0); coordinateRotation {{ type axesRotation; e1 (1 0 0); e2 (0 1 0); }} }} }} }}\n",
            "constant/physicalProperties": f"FoamFile {{ version 2.0; format ascii; class dictionary; object physicalProperties; }}\nviscosityModel constant;\nnu {mu/rho:.6e};\n",
            "constant/momentumTransport": "FoamFile { version 2.0; format ascii; class dictionary; object momentumTransport; }\nsimulationType laminar;\n",
            "0/U": (f"FoamFile {{ version 2.0; format ascii; class volVectorField; object U; }}\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 {Uin:.6f});\nboundaryField {{ reactor_column_inlet {{ type fixedValue; value uniform (0 0 {Uin:.6f}); }} reactor_column_outlet {{ type zeroGradient; }} reactor_column_walls {{ type noSlip; }} outerWall {{ type slip; }} }}\n" if a.flow_direction == "upflow" else f"FoamFile {{ version 2.0; format ascii; class volVectorField; object U; }}\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 -{Uin:.6f});\nboundaryField {{ reactor_column_outlet {{ type fixedValue; value uniform (0 0 -{Uin:.6f}); }} reactor_column_inlet {{ type zeroGradient; }} reactor_column_walls {{ type noSlip; }} outerWall {{ type slip; }} }}\n"),
            "0/p": f"FoamFile {{ version 2.0; format ascii; class volScalarField; object p; }}\ndimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\nboundaryField {{\n{p_boundary}    reactor_column_walls {{ type zeroGradient; }}\n    outerWall {{ type zeroGradient; }}\n}}\n",
            "0/bed_zone": "FoamFile { version 2.0; format ascii; class volScalarField; object bed_zone; }\ndimensions [0 0 0 0 0 0 0];\ninternalField uniform 0;\nboundaryField { reactor_column_inlet { type zeroGradient; } reactor_column_outlet { type zeroGradient; } reactor_column_walls { type zeroGradient; } outerWall { type zeroGradient; } }\n",
            "system/fvSchemes": "FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }\nddtSchemes { default steadyState; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; div(phi,U) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }\nlaplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n",
            "system/fvSolution": "FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }\nsolvers { p { solver GAMG; tolerance 1e-06; relTol 0.1; smoother GaussSeidel; } U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.1; } }\nSIMPLE { nNonOrthogonalCorrectors 2; consistent no; pRefCell 0; pRefValue 0; residualControl { p 1e-7; U 1e-7; } }\nrelaxationFactors { fields { p 0.1; } equations { U 0.3; } }\n",
            "system/controlDict": f'FoamFile {{ version 2.0; format ascii; class dictionary; object controlDict; }}\napplication foamRun; solver incompressibleFluid; startFrom startTime; startTime 0; stopAt endTime; endTime {int(a.end_time)}; deltaT 1; writeControl timeStep; writeInterval 100; purgeWrite 0; writeFormat ascii; writePrecision 6; writeCompression off; timeFormat general; timePrecision 6; runTimeModifiable true;\nfunctions {{ inletPressure {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); writeControl timeStep; writeInterval 10; log false; writeFields false; patch {inlet_patch}; operation areaAverage; fields (p); }} writeBedZone {{ type writeObjects; libs ("libutilityFunctionObjects.so"); objects (bed_zone); writeControl writeTime; }} outletPressure {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); writeControl timeStep; writeInterval 10; log false; writeFields false; patch {outlet_patch}; operation areaAverage; fields (p); }} }}\n',
        })
        
        cmds = ("blockMesh", "snappyHexMesh -overwrite", "topoSet", "setFields", "foamRun -solver incompressibleFluid", "foamToVTK -cellSet packedBedZone")
        for cmd in cmds: run_cmd(cmd, case)
        
        inf, outf = sorted(glob.glob(f"{case}/postProcessing/inletPressure/*/surfaceFieldValue.dat")), sorted(glob.glob(f"{case}/postProcessing/outletPressure/*/surfaceFieldValue.dat"))
        if inf and outf: 
            dp_cfd = (float([l.split()[-1] for l in open(inf[-1]) if l.strip() and not l.startswith("#")][-1]) - float([l.split()[-1] for l in open(outf[-1]) if l.strip() and not l.startswith("#")][-1])) * rho

    kin = run_breakthrough_suite(a.excel, a.D, a.Z, a.mass, a.Q, a.C0, out_plot=f"{out}/breakthrough_models_fit.png") if os.path.exists(a.excel) else None
    rtd = analyze_rtd_from_excel(a.rtd_excel, Vm3*1e6*a.porosity, a.Q, out_plot=f"{out}/rtd_analysis.png") if (a.rtd_excel and a.rtd_excel.lower() != "none" and os.path.exists(a.rtd_excel)) else None
    qe, qb = (kin["Thomas_Qe_mg_g"], kin["qb_mg_g"]) if kin else (1.5, 1.1)
    opt = run_aspect_ratio_optimization("fixed-bed", a.Q_plant, ebct, a.currency, a.temp_C, a.elec_cost, {"C0_mg_L":a.C0,"Qe_mg_g":qe,"qb_mg_g":qb,"bulk_density_kg_m3":rhob,"dp_mm":a.dp,"porosity":a.porosity}, out_plot=f"{out}/scaleup_optimization.png")
    plant = run_plant_scaleup(a.Q_plant, a.C0, ebct, qe, qb, rhob, a.dp, a.porosity, opt["best"]["ratio"], electricity_cost=a.elec_cost, currency=a.currency, temp_C=a.temp_C)
    geom = {"D_cm":a.D*100,"H_cm":a.H*100,"Z_cm":a.Z*100,"V_mL":Vm3*1e6,"bulk_density":rhob,"porosity":a.porosity,"Q_mL_min":a.Q,"ebct_min":ebct,"U_inlet":Uin,"U0":U0,"Ui":U0/a.porosity,"Re_p":rho*U0*dpm/mu,"dp_m":dpm,"temp_C":a.temp_C}
    cfd = {"dp_cfd":dp_cfd,"dp_ergun":dp_erg,"err_pct":abs(dp_cfd-dp_erg)/max(dp_erg,1e-6)*100} if dp_cfd is not None else None
    generate_engineering_datasheet("fixed-bed", geom, cfd, kin, rtd, plant, opt_res=opt, run_id=a.id, breakthrough_plot=f"{out}/breakthrough_models_fit.png", rtd_plot=f"{out}/rtd_analysis.png", out_md=f"{out}/Engineering_Design_Report.md", out_pdf=f"{out}/Engineering_Design_Report.pdf")

if __name__ == "__main__":
    main()
