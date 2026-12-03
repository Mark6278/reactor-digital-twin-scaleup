import argparse, math, os, shutil
from cad_cfd.bubble_column.utils import run_cmd, write_case_files, box_blockmesh, snappy_dict, write_column_stl
from process_scaleup.kla_estimator import compute_gas_liquid_kLa
from process_scaleup.rtd_analyzer import analyze_rtd_from_excel
from process_scaleup.plant_scaleup import water_properties, run_bubble_plant_scaleup
from process_scaleup.optimizer import run_aspect_ratio_optimization
from reporting.generate_datasheet import generate_engineering_datasheet

def main():
    p = argparse.ArgumentParser()
    for k, d in [("D",0.05),("H",0.40),("H-liquid",0.25),("Q",150.0),("Q-gas",300.0),("Q-plant",10.0),("temp-C",25.0),("elec-cost",0.12),("end-time",1.2)]:
        p.add_argument(f"--{k}", type=float, default=d)
    p.add_argument("--bubble-mm", type=float, default=None)
    p.add_argument("--rtd-excel", default=None)
    p.add_argument("--currency", default="EUR")
    p.add_argument("--high-res-sparger", action="store_true")
    p.add_argument("--skip-cfd", action="store_true")
    p.add_argument("--id", default="bubble_column_run")
    a = p.parse_args()

    out, case = f"results/{a.id}", f"results/{a.id}/run"
    os.makedirs(out, exist_ok=True)

    R, Ql, Qg = a.D/2, (a.Q/60)*1e-6, (a.Q_gas/60)*1e-6
    area = math.pi * R**2
    Vm3 = area * a.H_liquid
    rho, mu, sig = water_properties(a.temp_C)
    r_spg = R * 0.68
    d_b = (a.bubble_mm * 1e-3) if a.bubble_mm else 0.0032

    if not a.skip_cfd and shutil.which("blockMesh"):
        write_column_stl(R, a.H, f"{case}/constant/triSurface/reactor_column.stl", rn=r_spg, ln=0.002)
        rb = R + 0.005
        U_liq = Ql / (math.pi * r_spg**2)
        pps = max(15, min(60, int(round((a.Q_gas/60.0)/(8.0*(math.pi/6.0)*(d_b*100.0)**3)))))
        u_jet = max(0.05, min(0.35, Qg/(8.0*math.pi*0.0025**2)))
        inj = "\n".join(
            f'hole{k} {{ type coneInjection; massTotal 1.0; uniformParcelSize nParticle; nParticle 1; SOI 0; '
            f'duration {max(a.end_time,10.0):.2f}; position ({R*0.52*math.cos(k*0.7854):.5f} {R*0.52*math.sin(k*0.7854):.5f} 0.002); '
            f'direction ({-min(0.45, max(0.0, (d_b*1000 - 1.2)*0.15))*math.sin(k*0.7854):.4f} {min(0.45, max(0.0, (d_b*1000 - 1.2)*0.15))*math.cos(k*0.7854):.4f} 1); parcelsPerSecond {pps}; flowRateProfile constant 1; Umag constant {u_jet:.5f}; '
            f'thetaInner constant 0; thetaOuter constant 28; sizeDistribution {{ type fixedValue; value {d_b:.5f}; }} }}'
            for k in range(8)
        )
        write_case_files(case, {
            "reactor.foam": "",
            "system/blockMeshDict": box_blockmesh(rb, rb, -0.02, a.H+0.02, 18 if a.high_res_sparger else 15, 18 if a.high_res_sparger else 15, 48 if a.high_res_sparger else 40),
            "system/snappyHexMeshDict": snappy_dict('reactor_column { type triSurfaceMesh; file "reactor_column.stl"; }', f'reactor_column {{ level (1 2); regions {{ inlet {{ level ({3 if a.high_res_sparger else 2} {3 if a.high_res_sparger else 2}); patchInfo {{ type patch; }} }} outlet {{ level (2 2); patchInfo {{ type patch; }} }} walls {{ level (2 2); patchInfo {{ type wall; }} }} }} }}', (0, 0, a.H*0.5)),
            "constant/g": "FoamFile { version 2.0; format ascii; class uniformDimensionedVectorField; object g; }\ndimensions [0 1 -2 0 0 0 0];\nvalue (0 0 -9.81);\n",
            "constant/physicalProperties": f"FoamFile {{ version 2.0; format ascii; class dictionary; object physicalProperties; }}\nviscosityModel constant;\nnu {mu/rho:.6e};\nrho {rho:.3f};\n",
            "constant/momentumTransport": "FoamFile { version 2.0; format ascii; class dictionary; object momentumTransport; }\nsimulationType RAS;\nRAS { model kEpsilon; turbulence on; printCoeffs on; }\n",
            "constant/cloudProperties": f'FoamFile {{ format ascii; class dictionary; location "constant"; object cloudProperties; }}\ntype collidingCloud;\nsolution {{ coupled true; transient yes; cellValueSourceCorrection off; interpolationSchemes {{ rho cell; U cellPoint; mu cell; curlUcDt cell; dUdt cell; DUcDt cell; }} integrationSchemes {{ U Euler; }} sourceTerms {{ schemes {{ U semiImplicit 1; }} }} }}\nconstantProperties {{ parcelTypeId 1; rhoMin 1e-15; minParcelMass 1e-15; rho0 1.225; youngsModulus 1e5; poissonsRatio 0.35; constantVolume false; alphaMax 0.65; }}\nsubModels {{ particleForces {{ sphereDrag; gravity; TomiyamaLift {{ sigma {sig:.5f}; }}; pressureGradient; nonInertialFrame {{ omega (0 0 {min(12.0, max(0.0, (d_b*1000 - 1.2)*4.0)):.2f}); }}; virtualMass {{ Cvm 0.5; }} }} injectionModels {{ {inj} }} dispersionModel stochasticDispersionRAS; patchInteractionModel localInteraction; localInteraction {{ patches ( reactor_column_walls {{ type rebound; e 0.85; mu 0.05; }} outerWall {{ type rebound; e 0.85; mu 0.05; }} reactor_column_inlet {{ type rebound; e 0.85; mu 0.05; }} reactor_column_outlet {{ type escape; }} ); }} heatTransferModel none; surfaceFilmModel none; collisionModel pairCollision; pairCollision {{ maxInteractionDistance {d_b*1.2:.5f}; writeReferredParticleCloud no; pairModel pairSpringSliderDashpot; pairSpringSliderDashpot {{ useEquivalentSize no; alpha 0.05; b 1.5; mu 0.05; cohesionEnergyDensity 0; collisionResolutionSteps 8; }} wallModel wallSpringSliderDashpot; wallSpringSliderDashpot {{ useEquivalentSize no; collisionResolutionSteps 8; youngsModulus 1e5; poissonsRatio 0.25; alpha 0.05; b 1.5; mu 0.05; cohesionEnergyDensity 0; }} U U; }} stochasticCollisionModel none; radiation off; }}\ncloudFunctions {{ liquidSurface {{ type particleCollector; mode concentricCircle; origin (0 0 {a.H_liquid:.5f}); normal (0 0 1); negateParcelsOppositeNormal no; refDir (1 0 0); radius (0.5); nSector 1; removeCollected yes; surfaceFormat none; resetOnWrite yes; log yes; }} }}\n',
            "0/U": f"FoamFile {{ version 2.0; format ascii; class volVectorField; object U; }}\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 {U_liq:.6f});\nboundaryField {{ reactor_column_inlet {{ type swirlFlowRateInletVelocity; origin (0 0 0); axis (0 0 1); volumetricFlowRate {Ql:.8e}; radialVelocity constant 0; tangentialVelocity constant {min(0.15, max(0.0, (d_b*1000 - 1.2)*0.04)):.4f}; value uniform (0 0 {U_liq:.6f}); }} reactor_column_outlet {{ type zeroGradient; }} reactor_column_walls {{ type noSlip; }} outerWall {{ type slip; }} }}\n",
            "0/p": "FoamFile { version 2.0; format ascii; class volScalarField; object p; }\ndimensions [0 2 -2 0 0 0 0];\ninternalField uniform 0;\nboundaryField { reactor_column_inlet { type zeroGradient; } reactor_column_outlet { type fixedValue; value uniform 0; } reactor_column_walls { type zeroGradient; } outerWall { type zeroGradient; } }\n",
            "0/k": "FoamFile { version 2.0; format ascii; class volScalarField; object k; }\ndimensions [0 2 -2 0 0 0 0];\ninternalField uniform 5e-2;\nboundaryField { reactor_column_inlet { type fixedValue; value uniform 5e-2; } reactor_column_outlet { type zeroGradient; } reactor_column_walls { type kqRWallFunction; value uniform 5e-2; } outerWall { type zeroGradient; } }\n",
            "0/epsilon": "FoamFile { version 2.0; format ascii; class volScalarField; object epsilon; }\ndimensions [0 2 -3 0 0 0 0];\ninternalField uniform 5e-2;\nboundaryField { reactor_column_inlet { type fixedValue; value uniform 5e-2; } reactor_column_outlet { type zeroGradient; } reactor_column_walls { type epsilonWallFunction; value uniform 5e-2; } outerWall { type zeroGradient; } }\n",
            "0/nut": "FoamFile { version 2.0; format ascii; class volScalarField; object nut; }\ndimensions [0 2 -1 0 0 0 0];\ninternalField uniform 0;\nboundaryField { reactor_column_inlet { type calculated; value uniform 0; } reactor_column_outlet { type calculated; value uniform 0; } reactor_column_walls { type nutkWallFunction; value uniform 0; } outerWall { type calculated; value uniform 0; } }\n",
            "system/topoSetDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object topoSetDict; }}\nactions ( {{ name headspace; type cellSet; action new; source boxToCell; box (-1 -1 {a.H_liquid:.5f}) (1 1 10); }} );\n",
            "constant/fvModels": 'FoamFile { version 2.0; format ascii; class dictionary; location "constant"; object fvModels; }\nclouds\n{\n    libs ("liblagrangianParcel.so" "liblagrangianParcelTurbulence.so");\n    type clouds;\n}\n',
            "system/fvSchemes": "FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }\nddtSchemes { default Euler; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; div(phi,U) Gauss linearUpwind grad(U); div(phi,k) Gauss upwind; div(phi,epsilon) Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }\nlaplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n",
            "system/fvSolution": "FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }\nsolvers { p { solver GAMG; tolerance 1e-06; relTol 0.05; smoother GaussSeidel; } pFinal { $p; relTol 0; } U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.05; } UFinal { $U; relTol 0; } k { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.05; } kFinal { $k; relTol 0; } epsilon { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-06; relTol 0.05; } epsilonFinal { $epsilon; relTol 0; } }\nPIMPLE { nOuterCorrectors 1; nCorrectors 2; nNonOrthogonalCorrectors 1; pRefCell 0; pRefValue 0; }\n",
            "system/controlDict": f"FoamFile {{ version 2.0; format ascii; class dictionary; object controlDict; }}\napplication foamRun; solver incompressibleFluid; startFrom startTime; startTime 0; stopAt endTime; endTime {a.end_time}; deltaT 0.005; writeControl adjustableRunTime; writeInterval {max(0.05, a.end_time/60.0):.4f}; purgeWrite 0; writeFormat ascii; writePrecision 6; writeCompression off; timeFormat general; timePrecision 6; runTimeModifiable true; adjustTimeStep yes; maxCo 1.0; maxDeltaT 0.01;\n",
        })
        for cmd in ("blockMesh", "snappyHexMesh -overwrite", "topoSet", "foamRun -solver incompressibleFluid", "foamToVTK"):
            run_cmd(cmd, case)

    Ug, Ul = Qg / area, Ql / area
    eg = min(max(0.672 * ((Ug * mu / sig)**0.578) * (((mu**4) * 9.81 / (rho * sig**3))**-0.131) * ((1.205 / rho)**0.062) * ((1.81e-5 / mu)**0.107), 0.01), 0.65)
    interfacial_a, kla_s = compute_gas_liquid_kLa(gas_holdup=eg, bubble_diameter_m=d_b)

    rtd_plot = f"{out}/rtd_analysis.png"
    rtd = analyze_rtd_from_excel(a.rtd_excel, Vm3*1e6, a.Q, out_plot=rtd_plot) if (a.rtd_excel and os.path.exists(a.rtd_excel)) else None

    tau_min = (Vm3 / max(Ql, 1e-12)) / 60.0
    Q_gas_plant = a.Q_plant * (Qg / max(Ql, 1e-12))
    plant = run_bubble_plant_scaleup(a.Q_plant, tau_min, Q_gas_plant_m3_h=Q_gas_plant, electricity_cost=a.elec_cost, currency=a.currency, temp_C=a.temp_C)
    opt = run_aspect_ratio_optimization("bubble-column", a.Q_plant, tau_min, currency=a.currency, temp_C=a.temp_C, elec_cost=a.elec_cost, Q_gas_plant_m3_h=Q_gas_plant, out_plot=f"{out}/scaleup_optimization.png")
    geom = {
        "D_cm": a.D * 100,
        "H_cm": a.H * 100,
        "Z_cm": a.H_liquid * 100,
        "V_mL": Vm3 * 1e6,
        "Q_mL_min": a.Q,
        "ebct_min": tau_min,
        "U_inlet": Ql / (math.pi * r_spg**2),
        "U0": Ul,
        "bulk_density": 0.0,
        "temp_C": a.temp_C,
    }
    bubble_info = {
        "regime": "Bubbly" if Ug < 0.03 else ("Transition" if Ug < 0.05 else "Churn-Turbulent"),
        "U0_gas": Ug,
        "eps_g": eg,
        "d32_mm": d_b * 1000,
        "a_interfacial": interfacial_a,
        "H_exp_cm": (a.H_liquid / max(1.0 - eg, 0.1)) * 100,
        "kLa_s": kla_s,
        "kLa_h": kla_s * 3600.0,
        "dp_hydro_pa": rho * 9.81 * a.H_liquid,
    }

    generate_engineering_datasheet(
        "bubble-column",
        geom,
        bubble_info=bubble_info,
        rtd_res=rtd,
        plant_res=plant,
        opt_res=opt,
        run_id=a.id,
        rtd_plot=rtd_plot,
        out_md=f"{out}/Engineering_Design_Report.md",
        out_pdf=f"{out}/Engineering_Design_Report.pdf",
    )

if __name__ == "__main__":
    main()