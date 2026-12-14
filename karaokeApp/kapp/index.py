from kapp import app
from flask import render_template

@app.route("/")
def index():
    return render_template("index.html")

# customer
def customer_view():
    return render_template("index.html")
def customer_process():
    return render_template("index.html")
# cashier


#manager



if __name__ == '__main__':
    with app.app_context():
        from admin import admin
        app.run(debug=True)