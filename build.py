import PyInstaller.__main__
import pathlib
import os
import shutil

import modules.console as console

main_file = pathlib.Path("main.py")

if not main_file.exists():
    console.err("The main.py file doesn't exist.")
    os._exit(1)

main_file = str(main_file.resolve())

output_folder = pathlib.Path("output")

if not output_folder.exists():
    console.log("Creating output folder")
    output_folder.mkdir()

output_folder = str(output_folder.resolve())

PyInstaller.__main__.run([
    main_file,
    "-F",
    "-n",
    "ram",
    "--distpath",
    output_folder
])

build_folder = pathlib.Path("build")

console.log("Clearing build folder")
shutil.rmtree(build_folder)
console.info("The file should be generated at output/ram(.exe)")