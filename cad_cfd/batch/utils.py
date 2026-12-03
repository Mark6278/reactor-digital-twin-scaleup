import os, subprocess

def run_cmd(cmd, cwd):
    print(f"[EXEC] {cmd}")
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(f"{cmd} failed:\n{r.stderr[-1500:]}")

def write_case_files(case_dir, files_dict):
    for rel, txt in files_dict.items():
        p = os.path.join(case_dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(txt)

def box_blockmesh(rx, ry, z0, z1, nx, ny, nz):
    return f"FoamFile {{ version 2.0; format ascii; class dictionary; object blockMeshDict; }}\nconvertToMeters 1;\nvertices ((-{rx:.4f} -{ry:.4f} {z0:.4f}) ({rx:.4f} -{ry:.4f} {z0:.4f}) ({rx:.4f} {ry:.4f} {z0:.4f}) (-{rx:.4f} {ry:.4f} {z0:.4f}) (-{rx:.4f} -{ry:.4f} {z1:.4f}) ({rx:.4f} -{ry:.4f} {z1:.4f}) ({rx:.4f} {ry:.4f} {z1:.4f}) (-{rx:.4f} {ry:.4f} {z1:.4f}));\nblocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1));\nedges ();\nboundary (outerWall {{ type patch; faces ((3 7 6 2)(0 4 7 3)(2 6 5 1)(1 5 4 0)(0 3 2 1)(4 5 6 7)); }});\n"

def snappy_dict(geom_str, surf_str, loc):
    lx, ly, lz = loc
    return f"FoamFile {{ version 2.0; format ascii; class dictionary; object snappyHexMeshDict; }}\ncastellatedMesh true; snap true; addLayers false;\ngeometry {{ {geom_str} }}\ncastellatedMeshControls {{ maxLocalCells 100000; maxGlobalCells 1500000; minRefinementCells 0; maxLoadUnbalance 0.10; nCellsBetweenLevels 1; features (); refinementSurfaces {{ {surf_str} }} resolveFeatureAngle 30; refinementRegions {{}} locationInMesh ({lx:.5f} {ly:.5f} {lz:.5f}); allowFreeStandingZoneFaces true; }}\nsnapControls {{ nSmoothPatch 1; tolerance 2.0; nSolveIter 5; nRelaxIter 2; nFeatureSnapIter 2; implicitFeatureSnap false; explicitFeatureSnap false; multiRegionFeatureSnap false; }}\naddLayersControls {{ relativeSizes true; layers {{}} expansionRatio 1.2; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; slipFeatureAngle 30; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedianAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}\nmeshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality -1e+30; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.02; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; }}\nwriteFlags (scalarLevels layerSets layerFields);\nmergeTolerance 1e-6;\n"
