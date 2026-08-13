import geoai_lulc_refinement as glr

outputs = glr.BuildLULC(
    individual_workspace=r"C:\GIS\AFE_Individual.gdb",
    final_workspace=r"C:\GIS\Final_LULC.gdb",
    scratch_workspace=r"C:\GIS\Scratch.gdb",
    final_dataset="Topo",
)

print(outputs)
