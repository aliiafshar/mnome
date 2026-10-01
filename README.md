# mnome

A simple GNOME menu launcher creator with GUI, written in Python.

## Features

* Works only on GNOME desktop environment
* GUI interface using Python's Tkinter
* CustomTkinter (CTk) version available with a modern interface
* Lets you select an executable and an optional icon
* Supports AppImage applications
* Creates a `.desktop` launcher file in `~/.local/share/applications`
* Adds your app to the GNOME menu

## Requirements

* GNOME desktop environment
* Python 3
* Tkinter (`sudo apt install python3-tk` on Debian/Ubuntu)
* CustomTkinter for the CTk version

## Usage

### Python / Tkinter version

1. Clone this repository:

```bash
git clone https://github.com/aliiafshar/mnome.git
cd mnome
```

2. Run the application:

```bash
python3 mnome.py
```

### CustomTkinter (CTk) version

Install CustomTkinter:

```bash
pip install customtkinter
```

Then run the CTk version:

```bash
python3 mnome_ctk.py
```

### AppImage version

An AppImage version is also available, allowing you to run `mnome` without installing Python or its dependencies.

Make the AppImage executable:

```bash
chmod +x mnome.AppImage
```

Then run it:

```bash
./mnome.AppImage
```

