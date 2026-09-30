from cx_Freeze import setup, Executable

setup(
    name = "ram",
    version = "0.0",
    description = "Roblox Account Manager",
    options = {
        "build_exe": {
            "build_exe": "output"
        }
    },
    executables = [
        Executable("main.py", target_name="ram", base=None)
    ]
)