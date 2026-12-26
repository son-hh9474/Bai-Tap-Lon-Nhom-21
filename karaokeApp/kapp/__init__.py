from flask import Flask
from urllib.parse import quote
from flask_sqlalchemy import SQLAlchemy
app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:%s@localhost/karaokedb?charset=utf8mb4" % quote("bB0908650232")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True

db = SQLAlchemy(app)
app.config["PAGE_SIZE"] = 8