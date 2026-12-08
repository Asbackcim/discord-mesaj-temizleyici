python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --onefile --noconsole --name DiscordMesajTemizleyici --collect-all customtkinter --noconfirm gui.py
