# Local chat backend

Run from the repository root with Python 3.10 or newer:

    python chat-backend/server.py

Open http://127.0.0.1:8765 in two browser tabs and choose different names. Messages are stored in SQLite and refresh about every two seconds.

This is a local prototype. It has no partner accounts or private hosting. Do not use it for personal conversations or expose it to the internet. The installed iPhone app cannot reach the computer's localhost address.

Camera and microphone controls in Settings request permission for a local preview and level test. They do not transmit media or place calls.
