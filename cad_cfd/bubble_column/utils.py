import math, numpy as np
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

def write_column_stl(R, H, path, rn=0.003, ln=0.04, n=24):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
    pts = list(zip(np.cos(ang), np.sin(ang)))
    prof = [(rn, -ln), (rn, 0.0), (R, 0.0), (R, H), (rn, H), (rn, H + ln)]
    def tri(f, a, b, c):
        nm = np.cross(np.array(b) - np.array(a), np.array(c) - np.array(a))
        nm /= max(np.linalg.norm(nm), 1e-12)
        nx, ny, nz = nm
        f.write(f"  facet normal {nx:.6e} {ny:.6e} {nz:.6e}\n    outer loop\n")
        for vx, vy, vz in (a, b, c):
            f.write(f"      vertex {vx:.6e} {vy:.6e} {vz:.6e}\n")
        f.write("    endloop\n  endfacet\n")
    with open(path, "w") as f:
        f.write("solid inlet\n")
        for (c1, s1), (c2, s2) in zip(pts, pts[1:] + pts[:1]):
            tri(f, (0, 0, -ln), (rn * c2, rn * s2, -ln), (rn * c1, rn * s1, -ln))
        f.write("endsolid inlet\nsolid outlet\n")
        for (c1, s1), (c2, s2) in zip(pts, pts[1:] + pts[:1]):
            tri(f, (0, 0, H + ln), (rn * c1, rn * s1, H + ln), (rn * c2, rn * s2, H + ln))
        f.write("endsolid outlet\nsolid walls\n")
        for (r1, z1), (r2, z2) in zip(prof[:-1], prof[1:]):
            for (c1, s1), (c2, s2) in zip(pts, pts[1:] + pts[:1]):
                a1, b1 = (r1 * c1, r1 * s1, z1), (r1 * c2, r1 * s2, z1)
                b2, a2 = (r2 * c2, r2 * s2, z2), (r2 * c1, r2 * s1, z2)
                tri(f, a1, b1, b2)
                tri(f, a1, b2, a2)
        f.write("endsolid walls\n")
