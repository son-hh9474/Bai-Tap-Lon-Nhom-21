from flask import Flask
from urllib.parse import quote
from flask_sqlalchemy import SQLAlchemy
import cloudinary
app = Flask(__name__)

app.secret_key = "karaoke-app-secret-key-nhom-21"
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:%s@localhost/karaokedb?charset=utf8mb4" % quote("Admin123@")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True

db = SQLAlchemy(app)
app.config["PAGE_SIZE"] = 8
cloudinary.config(cloud_name='tqswqhto', api_key='268374446554178', api_secret='fSUqL-zLXWXngXzujD61VrzMIp4')
