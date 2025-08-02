from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'quickdesk-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quickdesk.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100))
    role = db.Column(db.String(10))  # user, agent, admin

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    subject = db.Column(db.String(200))
    description = db.Column(db.Text)
    category = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Open')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Routes
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login or use a different email.', 'danger')
            return redirect('/register')

        new_user = User(name=name, email=email, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()
        flash('Registered successfully! Please login.', 'success')
        return redirect('/login')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email, password=password).first()
        if user:
            session['user_id'] = user.id
            session['role'] = user.role
            if user.role == 'agent':
                return redirect('/dashboard/agent')
            return redirect('/dashboard/user')
        else:
            flash('Invalid credentials', 'danger')
    return render_template('login.html')

@app.route('/dashboard/user')
def user_dashboard():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect('/login')
    tickets = Ticket.query.filter_by(user_id=session['user_id']).all()
    return render_template('dashboard_user.html', tickets=tickets)

@app.route('/dashboard/agent')
def agent_dashboard():
    if 'user_id' not in session or session['role'] != 'agent':
        return redirect('/login')
    tickets = Ticket.query.all()
    return render_template('dashboard_agent.html', tickets=tickets)

@app.route('/create_ticket', methods=['GET', 'POST'])
def create_ticket():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect('/login')
    if request.method == 'POST':
        subject = request.form['subject']
        description = request.form['description']
        category = request.form['category']
        new_ticket = Ticket(user_id=session['user_id'], subject=subject, description=description, category=category)
        db.session.add(new_ticket)
        db.session.commit()
        return redirect('/dashboard/user')
    return render_template('create_ticket.html')

@app.route('/update_status/<int:id>', methods=['POST'])
def update_status(id):
    if 'user_id' not in session or session['role'] != 'agent':
        return redirect('/login')
    ticket = Ticket.query.get(id)
    ticket.status = request.form['status']
    db.session.commit()
    return redirect('/dashboard/agent')

@app.route('/ticket/<int:id>')
def ticket_detail(id):
    ticket = Ticket.query.get_or_404(id)
    return render_template('ticket_detail.html', ticket=ticket)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
