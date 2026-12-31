from flask import Flask
from urllib.parse import quote
from flask_sqlalchemy import SQLAlchemy
import cloudinary
from flask_login import LoginManager
app = Flask(__name__)

app.secret_key = "karaoke-app-secret-key-nhom-21"
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://MBxUEuWaGN3ZvUt.root:%s@gateway01.ap-northeast-1.prod.aws.tidbcloud.com:4000/karaokedb?charset=utf8mb4" % quote("BYMcMp9IlIPXNXHn")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True

app.config["MAIL_SENDER"] = "karaoketest2802@gmail.com"
app.config["MAIL_PASSWORD"] = "sngs jqcx fuff hgxu"

db = SQLAlchemy(app)
login = LoginManager(app)
app.config["PAGE_SIZE"] = 8
cloudinary.config(cloud_name='tqswqhto', api_key='268374446554178', api_secret='fSUqL-zLXWXngXzujD61VrzMIp4')

from kapp import index, admin