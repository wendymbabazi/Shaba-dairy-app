from flask import Flask

app = Flask(__name__)

@app.route('/')
def home():
    return "Hello Shaba Milk Bar! Your app is working."

if __name__ == '__main__':
    app.run(debug=True)

