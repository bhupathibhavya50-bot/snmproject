from flask import Flask,request,url_for,redirect,render_template,flash,session,send_file
from flask_session import Session
from Otp import genotp
import flask_excel as excel
from stoken import endata,dndata
from cmail import send_mail
import mysql.connector
from mysql.connector import (connection)
from io import BytesIO
mydb=connection.MySQLConnection(user='root',host='localhost',password='admin',database='snmproject')
app=Flask(__name__)
excel.init_excel(app)
app.secret_key="bhavyaabhi"
app.config['SESSION_TYPE']='filesystem'
Session(app)

# FOR WELCOME

@app.route("/")
def home():
    return render_template("Welcome.html")

# FOR REGISTER

@app.route("/register",methods=["GET","POST"])  
def register():
    if request.method=="POST":
        username=request.form["uname"]
        useremail=request.form["uemail"]
        userpassword=request.form["password"]
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where useremail=%s',[useremail])
            count_email=cursor.fetchone()  #(1) or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not verify email')
            return redirect(url_for('register'))
        else:
            if count_email[0]==0:
                server_otp=genotp()
                userdata={'username':username,'useremail':useremail,'userpassword':userpassword,'server_otp':server_otp}
                # return server_otp     # for otp
                subject="OTP for SNM_APP"
                body=f"use the given otp for user registration{server_otp}"
                send_mail(to=useremail,subject=subject,body=body)
                flash("OTP has been sent to given email")
                return redirect(url_for("otpverify",var_data=endata(data=userdata)))
            elif count_email[0]==1:
                flash('email already existed')
        
    return render_template("register.html") 

# FOR OTP

@app.route('/otpverify/<var_data>',methods=['GET','POST'])
def otpverify(var_data):
    if request.method=='POST':
        user_otp=request.form['userotp']
        try:
            user_data=dndata(var_data)
        except Exception as e:
            print(e)
            flash('invalid otp pls try again')
            return redirect(url_for('register'))
        else:
            if user_data['server_otp']==user_otp:
                cursor=mydb.cursor()
                cursor.execute('insert into users(username,useremail,userpassword) values(%s,%s,%s)',[user_data['username'],user_data['useremail'],user_data['userpassword']])
                mydb.commit()
                flash('user details stored')
                return redirect(url_for('login'))
            else:
                flash('otp was wrong')
    return render_template("Otp.html")
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        login_useremail=request.form.get('uemail').strip()
        login_password=request.form.get('password').strip()
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where useremail=%s',[login_useremail])
            count_email=cursor.fetchone()
        except Exception as e:
            print(e)
            flash('could not connect to db')
            return redirect(url_for('login'))
        else:
            if count_email[0]==1:
                cursor.execute('select userpassword from users where useremail=%s',[login_useremail])
                stored_password=cursor.fetchone()
                cursor.close()
                if stored_password[0]==login_password:
                    flash('Login successful')
                    session['user']=login_useremail
                    return redirect(url_for('dashboard'))
                else:
                    flash('password invalid')
                    return redirect(url_for('login'))
            else:
                flash('user not found pls check')


    return render_template('login.html')
@app.route('/dashboard',methods=['GET','POST'])
def dashboard():
    if session.get('user'):
        return render_template('dashboard.html')
    else:
        flash('pls login to get dashboard')
        return redirect(url_for('login'))
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
    if session.get('user'):
        if request.method=='POST':
            title=request.form.get('title','').strip()
            notesContent=request.form.get('content','').strip()
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from users where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()
                if user_id:
                    cursor.execute('insert into notesdata(notestitle,notescontent,userid) values(%s,%s,%s)',[title,notesContent,user_id[0]])
                    mydb.commit()
                    cursor.close()
                else:
                    print(user_id)
                    flash('user not verified')
                    return redirect(url_for('addnotes'))

            except Exception as e:
                print(e)
                flash('could not add notes')
                return redirect(url_for('addnotes'))
            else:
                flash('Notes added successfully')
        return render_template('addnotes.html')
    else:
        flash('pls login to add notes')
        return redirect(url_for('login'))
@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from notesdata where userid=%s',[user_id[0]])
                notesdata=cursor.fetchall()    #[(1),'python','programming',2026-01-23 16.07),(2,'mysql','declarative language','2026-01-23 16.09)]
            else:
                flash('could not verify user')
                return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallnotes.html',notesdata=notesdata)
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from notesdata where userid=%s and notesid=%s',[user_id[0],nid])
                notesdata=cursor.fetchone()    #[(1,'python','programming',2026-01-23 16.07)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewnotes.html',notesdata=notesdata)
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
@app.route('/deletenotes/<nid>')
def deletenotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('delete  from notesdata where userid=%s and notesid=%s',[user_id[0],nid])    #[(1,'python','programming',2026-01-23 16.07)]
                mydb.commit()
                cursor.close()
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
           flash('Notes deleted successfully')
           return redirect(url_for('viewallnotes'))
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
@app.route('/updatenotes/<nid>',methods=['GET','POST'])
def updatenotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from notesdata where userid=%s and notesid=%s',[user_id[0],nid])
                notesdata=cursor.fetchone()    #[(1,'python','programming',2026-01-23 16.07)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            if request.method=='POST':
                updated_title=request.form['title']
                updated_content=request.form['content']
                try:
                    cursor.execute('update notesdata set notestitle=%s,notescontent=%s where notesid=%s',[updated_title,updated_content,nid,user_id[0]])
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('could not update notes data')
                    return redirect(url_for('updatenotes',nid=nid))
                else:
                    flash('notes updated successfully')
                return render_template('updatenotes.html',notesdata=notesdata)
    else:
        flash('pls login to update notes')
        return redirect(url_for('login'))
@app.route('/getexceldata')
def getexceldata():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from notesdata where userid=%s',[user_id[0]])
                notesdata=cursor.fetchall()    #[(1),'python','programming',2026-01-23 16.07),(2,'mysql','declarative language','2026-01-23 16.09)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            array_data=[list(i) for i in notesdata]  #array
            columns=['Notesid','Title','Content','Userid','Time']
            array_data.insert(0,columns)
            return excel.make_response_from_array(array_data,'xlsx',filename='notesdata')
    else:
        flash('pls login to view all notes')
@app.route('/uploadfile',methods=['GET','POST'])
def uploadfile():
    if session.get('user'):
        if request.method=='POST':
            fileobj=request.files['Filedata']
            filedata=fileobj.read()
            fname=fileobj.filename
            try:
                cursor.mydb.cursor(buffered=True)
                cursor.execute('select userid from users where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()
                cursor.execute('select count(*) from filesdata where filename=%s',[fname])
                filecount=cursor.fetchone()
                if user_id:
                    if filecount[0]==0:
                        cursor.execute('insert into filesdata(filename,filecontent,userid) values(%s,%s,%s)',[fname,filedata,user_id[0]])
                        mydb.commit()
                        cursor.close()
                    else:
                        flash('file already existed')
                        return redirect(url_for('uploadfile'))
                else:
                    flash('could not verify user')
                    return redirect(url_for('uploadfile'))
            except Exception as e:
                print(e)
                flash('could not upload file')
                return redirect(url_for('uploadfile'))
            else:
                flash('file uploded successfully')           
        return render_template('uploadfile.html')
    else:
        flash('pls login to upload a file')
        return redirect(url_for('login'))
@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from fileesdata where userid=%s and fileid=%s',[user_id[0]])
                filesdata=cursor.fetchall()    #[(1),'python','programming',2026-01-23 16.07),(2,'mysql','declarative language','2026-01-23 16.09)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch files data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallfiles.html',filesdata=filesdata)
    else:
        flash('pls login to view all files')
        return redirect(url_for('login'))
@app.route('/viewfile/<fid>')
def viewfile(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from fileesdata where userid=%s and fileid=%s',[user_id[0]])
                filesdata=cursor.fetchall()    #[(1),'python','programming',2026-01-23 16.07),(2,'mysql','declarative language','2026-01-23 16.09)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch files data')
            return redirect(url_for('dashboard'))
        else:
            byte_array=BytesIO(file_data[2])
            return send_file(byte_array,download_name=file_data[1],as_attachment=False)
    else:
        flash('pls login to view file')
        return redirect(url_for('login'))
@app.route('/downloadfile/<fid>')
def downloadfilefile(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('select * from fileesdata where userid=%s and fileid=%s',[user_id[0]])
                filesdata=cursor.fetchall()    #[(1),'python','programming',2026-01-23 16.07),(2,'mysql','declarative language','2026-01-23 16.09)]
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch files data')
            return redirect(url_for('dashboard'))
        else:
            byte_array=BytesIO(file_data[2])
            return send_file(byte_array,download_name=file_data[1],as_attachment=True)
    else:
        flash('pls login to view file')
        return redirect(url_for('login'))
@app.route('/deletefiles/<fid>')
def deletefiles(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()
            if user_id:
                cursor.execute('delete  from filesdata where userid=%s and fileeid=%s',[user_id[0],fid])    #[(1,'python','programming',2026-01-23 16.07)]
                mydb.commit()
                cursor.close()
            else:
                flash('could not verify user')
        except Exception as e:
            print(e)
            flash('could not fetch files data')
            return redirect(url_for('dashboard'))
        else:
           flash('files deleted successfully')
           return redirect(url_for('viewallfiles'))
    else:
        flash('pls login to view all files')
        return redirect(url_for('login'))
@app.route('/search',methods=['POST'])
def search():
    if session.get('user'):
        search_data=request.form['search_value']
        strg=['A-Z0-9a-z']
        pattern=re.compile(f'^{strg}',re.IGNORECASE)
        if pattern.match(search_data):
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from users where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()
                if user_id:
                    cursor.execute('select * from notesdata where userid=%s and notestitle like %s',[user_id[0],search_data+'%'])
                    search_result=cursor.fetchall()    
                    flash('could not verify user')
                    return redirect(url_for('dashboard'))
            except Exception as e:
                print(e)
                flash('could not fetch notes data')
                return redirect(url_for('dashboard'))
            else:
                return render_template('viewallnotes.html',notesdata=search_result)
        else:
            flash('Invalid search')
            return redirect(url_for('dashboard'))
    else:
        flash('pls login to search notes')
        return redirect(url_for('login'))
@app.route('/logout')
def logout():
    if session.get('user'):
        session.pop('user')
        return redirect(url_for('login'))
    else:
        flash('pls login to logout')
        return redirect(url_for('login'))
app.run(debug=True,use_reloader=True)