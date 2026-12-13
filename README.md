# Roblox Account Manager (wip)
![Preview](/imgs/preview.png)

A cross-platform Roblox Account Manager created in Python.

**NOTE: Since this is still work in progress, some features might be rushed, broken, not work on specific setups or all of the above.**

## Usage
If you wish to give this program a shot, you can go download it in [releases](https://github.com/fiatsco/ram/releases/latest) or [compile it yourself](#compiling--modifying). If you are suspicious about the program, you can read it's source, since it's automatically compiled using Github Actions. If you wish to help me, you can also report issues and suggest new features in the [issues](https://github.com/fiatsco/ram/issues) tab or create a [pull request](https://github.com/fiatsco/ram/pulls).

## AI Clarification
Since there has been a rise of AI projects, I want to be honest about my usage about it. The project is **AI ASSISTED**. Most of the code is written by me, while only small portion of it is actually written by AI. To be specific (the list will be updated if more use cases happen):
- Encryption, because I didn't know how to implement it properly while allowing for passphrases. (I could have just searched for it but I was lazy.)

In this case, it would be hypocritical for me to not allow AI usage, hence why you can submit AI-assisted code / issues. Again, **AI-ASSISTED**. If you're just submitting slop, then there's a lower chance for it to actually get accepted.

## Compiling / Modifying
To modify the program, you need to first download the repository using `git clone` or by clicking "Code", then "Download ZIP" and extracting it to any location you want.

```
git clone https://github.com/fiatsco/ram
```

Once done, make sure to create a virtual environment and download all the requirements:
```
python -m venv venv
./venv/bin/pip install -r requirements.txt
```

If you only want to modify the program, then you're good to go! But if you want to compile it, you need to do one more thing. If you haven't noticed already, this program uses [cx_freeze](https://pypi.org/project/cx-Freeze/). It allows us to compile any python programs into runnable executables/applications. 

If you want to compile the program, you need to run this:
```
python setup.py build
```

This will build a program and you will see 3 new folders: \_\_pycache\_\_, ram.egg-info and output. You can remove \_\_pycache\_\_ and ram.egg-info, since your compiled program is in output. **Keep in mind that it only compiles for your machine's operating system.** If you want to compile for Linux when you're on Windows, you won't be able to do that without running a Virtual Machine, using Github Actions or using Windows Subsystem for Linux.