# Paste this into the WSGI configuration file on the PythonAnywhere "Web" tab.
# Replace YOUR_USERNAME with your PythonAnywhere username.
import sys

project = "/home/YOUR_USERNAME/eduguard-ai"
if project not in sys.path:
    sys.path.insert(0, project)

from wsgi import app as application  # noqa: E402,F401
