import webbrowser
import os

html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Simple Web Page</title>
</head>
<body>
    <h1>Hello, Harry!</h1>
    <p>This is a simple web page created with Python.</p>
</body>
</html>
"""

with open("index.html", "w") as f:
    f.write(html_content)

print("index.html created. Opening in browser.")
webbrowser.open("index.html")
