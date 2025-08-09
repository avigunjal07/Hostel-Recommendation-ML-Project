from flask import Flask, render_template, request, redirect, session, url_for
import pandas as pd
import csv
import os

app = Flask(__name__)
app.secret_key = "hostelhub_secret_key"

# File paths
HOSTEL_CSV = 'final_combined_hostel_recommendations.csv'
USER_CSV = 'users.csv'
OWNER_CSV = 'owners.csv'
REVIEWS_CSV = 'reviews.csv'
LEAVE_CSV = 'leave_details.csv'

# Ensure essential CSVs exist
for file in [USER_CSV, OWNER_CSV, 'attendance.csv', 'mess_details.csv', 'room_details.csv', LEAVE_CSV]:
    if not os.path.exists(file):
        with open(file, 'w', newline='') as f:
            if 'leave' in file:
                csv.writer(f).writerow(['Owner', 'Student Name', 'Room Number', 'From Date', 'To Date', 'Reason'])
            elif 'attendance' in file:
                csv.writer(f).writerow(["Hostel Owner", "Student Name", "Date", "Status"])
            elif 'mess' in file:
                csv.writer(f).writerow(["Hostel Owner", "Menu", "Timings"])
            elif 'room' in file:
                csv.writer(f).writerow(["Hostel Owner", "Room Number", "Capacity", "Occupancy", "Students"])
            else:
                pd.DataFrame(columns=['username', 'password']).to_csv(file, index=False)

# Load hostel data
if os.path.exists(HOSTEL_CSV):
    df = pd.read_csv(HOSTEL_CSV)
else:
    df = pd.DataFrame(columns=["Hostel Name", "Location", "Type", "Phone Number", "Email", "Image", "Google Maps URL",
                               "Near College", "Registration Form URL", "AC/Non-AC", "Rating", "WiFi", "CCTV",
                               "Hostel Owner Name", "Facilities", "Payment Type", "Visiting Hours", "Parking",
                               "Laundry", "Distance from College", "Tenant Type", "Common Areas", "Mess Type",
                               "Room Sharing", "Dining Room", "Monthly Rent (INR)"])
df.fillna("Not Available", inplace=True)

# Ensure reviews.csv exists
if not os.path.exists(REVIEWS_CSV):
    pd.DataFrame(columns=['Hostel Name', 'username', 'review', 'rating']).to_csv(REVIEWS_CSV, index=False)

# ====== ROUTES ======

@app.route('/')
def home():
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        role = request.form['role']
        username = request.form['username']
        password = request.form['password']

        target_file = USER_CSV if role == 'user' else OWNER_CSV
        df_target = pd.read_csv(target_file)

        if username in df_target['username'].values:
            return "Username already exists."

        df_target.loc[len(df_target)] = {'username': username, 'password': password}
        df_target.to_csv(target_file, index=False)
        return redirect(url_for('home'))
    return render_template('register.html')


@app.route('/login', methods=['POST'])
def login():
    role = request.form['role']
    username = request.form['username']
    password = request.form['password']

    target_file = USER_CSV if role == 'user' else OWNER_CSV
    df_users = pd.read_csv(target_file)

    user = df_users[(df_users['username'] == username) & (df_users['password'] == password)]

    if not user.empty:
        session['username'] = username
        session['role'] = role
        if role == 'user':
            return redirect(url_for('college_selection'))
        else:
            return redirect(url_for('owner_dashboard'))
    else:
        return "Invalid login credentials."


@app.route('/college_selection', methods=['GET', 'POST'])
def college_selection():
    if 'username' not in session or session['role'] != 'user':
        return redirect(url_for('home'))

    colleges = sorted(df['Near College'].unique())

    if request.method == 'POST':
        selected_college = request.form['college']
        return redirect(url_for('recommend_hostels', college=selected_college))

    return render_template('college_selection.html', colleges=colleges)


@app.route('/recommend_hostels/<college>')
def recommend_hostels(college):
    if 'username' not in session or session['role'] != 'user':
        return redirect(url_for('home'))

    filtered = df[df['Near College'] == college]
    return render_template('recommendations.html', hostels=filtered.to_dict(orient='records'))

@app.route('/hostel/<hostel_name>', methods=['GET', 'POST'])
def hostel_detail(hostel_name):
    if 'username' not in session:
        return redirect(url_for('home'))

    hostel = df[df['Hostel Name'] == hostel_name].iloc[0].to_dict()
    reviews_df = pd.read_csv(REVIEWS_CSV)

    if request.method == 'POST':
        review = request.form['review']
        rating = request.form['rating']
        new_review = pd.DataFrame([{
            'Hostel Name': hostel_name,
            'username': session['username'],
            'review': review,
            'rating': rating
        }])
        reviews_df = pd.concat([reviews_df, new_review], ignore_index=True)
        reviews_df.to_csv(REVIEWS_CSV, index=False)

    reviews = reviews_df[reviews_df['Hostel Name'] == hostel_name].to_dict(orient='records')
    return render_template('hostel_detail.html', hostel=hostel, reviews=reviews)


@app.route('/owner_dashboard')
def owner_dashboard():
    if 'username' not in session or session['role'] != 'owner':
        return redirect(url_for('home'))

    # Fetch the hostels owned by the logged-in owner
    owner_name = session['username']
    owned_hostels = df[df['Hostel Owner Name'].str.lower() == owner_name.lower()]
    return render_template('owner_dashboard.html', hostels=owned_hostels.to_dict(orient='records'))


@app.route('/delete_hostel/<hostel_name>', methods=['POST'])
def delete_hostel(hostel_name):
    if 'username' not in session or session['role'] != 'owner':
        return redirect(url_for('home'))

    # Read the existing hostel data
    global df
    df = pd.read_csv(HOSTEL_CSV)

    # Remove the hostel from the DataFrame
    df = df[df['Hostel Name'] != hostel_name]

    # Save the updated DataFrame back to the CSV file
    df.to_csv(HOSTEL_CSV, index=False)

    return redirect(url_for('owner_dashboard'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/add_hostel', methods=['GET', 'POST'])
def add_hostel():
    if 'username' not in session or session['role'] != 'owner':
        return redirect(url_for('home'))

    if request.method == 'POST':
        # Collect hostel details from the form
        new_hostel = {
            "Hostel Name": request.form['hostel_name'],
            "Location": request.form['location'],
            "Type": request.form['type'],
            "Phone Number": request.form['phone'],
            "Email": request.form['email'],
            "Image": request.form['image_url'],
            "Google Maps URL": request.form['map_url'],
            "Near College": request.form['near_college'],
            "Registration Form URL": request.form['form_url'],
            "AC/Non-AC": request.form['ac_type'],
            "Rating": request.form['rating'],
            "WiFi": request.form['wifi'],
            "CCTV": request.form['cctv'],
            "Hostel Owner Name": session['username'],
            "Facilities": request.form['facilities'],
            "Payment Type": request.form['payment_type'],
            "Visiting Hours": request.form['visiting_hours'],
            "Parking": request.form['parking'],
            "Laundry": request.form['laundry'],
            "Distance from College": request.form['distance'],
            "Tenant Type": request.form['tenant_type'],
            "Common Areas": request.form['common_areas'],
            "Mess Type": request.form['mess_type'],
            "Room Sharing": request.form['room_sharing'],
            "Dining Room": request.form['dining_room'],
            "Monthly Rent (INR)": request.form['monthly_rent']
        }

        # Read the existing data from the CSV
        global df
        df = pd.read_csv(HOSTEL_CSV)

        # Append the new hostel to the DataFrame
        df = pd.concat([df, pd.DataFrame([new_hostel])], ignore_index=True)

        # Save the updated DataFrame back to the CSV file
        df.to_csv(HOSTEL_CSV, index=False)

        return redirect(url_for('owner_dashboard'))

    return render_template('add_hostel.html')


@app.route('/attendance', methods=['GET', 'POST'])
def attendance():
    owner_email = session.get('email')
    file_path = 'attendance.csv'

    if request.method == 'POST':
        student = request.form['student']
        date = request.form['date']
        status = request.form['status']

        new_record = {
            'Student Name': student,
            'Date': date,
            'Status': status,
            'Hostel Owner': owner_email
        }

        # Create file if not exists or is empty
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            pd.DataFrame([new_record]).to_csv(file_path, index=False)
        else:
            df = pd.read_csv(file_path)
            df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
            df.to_csv(file_path, index=False)

    try:
        df = pd.read_csv(file_path)
        records = df[df['Hostel Owner'] == owner_email].to_dict('records')
    except (FileNotFoundError, pd.errors.EmptyDataError, KeyError):
        records = []

    return render_template('attendance.html', records=records)
@app.route('/mess', methods=['GET', 'POST'])
def mess_details():
    if 'username' not in session or session['role'] != 'owner':
        return redirect(url_for('home'))

    filename = 'mess_details.csv'
    mess_df = pd.read_csv(filename)

    if request.method == 'POST':
        menu = request.form['menu']
        timings = request.form['timings']

        new_entry = pd.DataFrame([{
            "Hostel Owner": session['username'],
            "Menu": menu,
            "Timings": timings
        }])
        mess_df = pd.concat([mess_df, new_entry], ignore_index=True)
        mess_df.to_csv(filename, index=False)

    filtered = mess_df[mess_df['Hostel Owner'] == session['username']]
    return render_template('mess.html', records=filtered.to_dict(orient='records'))

@app.route('/room_details', methods=['GET', 'POST'])
def room_details():
    owner_email = session.get('email')
    file_path = 'room_details.csv'

    if request.method == 'POST':
        room = request.form['room']
        capacity = request.form['capacity']
        student = request.form['student']

        new_record = {
            'Room Number': room,
            'Capacity': capacity,
            'Students': student,
            'Occupancy': 1,
            'Hostel Owner': owner_email
        }

        # Create if not exists or append
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            pd.DataFrame([new_record]).to_csv(file_path, index=False)
        else:
            df = pd.read_csv(file_path)
            df = pd.concat([df, pd.DataFrame([new_record])], ignore_index=True)
            df.to_csv(file_path, index=False)

    try:
        df = pd.read_csv(file_path)
        df = df[df['Hostel Owner'] == owner_email]
        records = df.to_dict('records')
    except (FileNotFoundError, pd.errors.EmptyDataError, KeyError):
        records = []

    return render_template('room_details.html', records=records)

@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/leave_details', methods=['GET', 'POST'])
def leave_details():
    owner_email = session.get('email')
    file_path = 'leave_details.csv'

    if request.method == 'POST':
        name = request.form['student_name']
        room = request.form['room_number']
        from_date = request.form['from_date']
        to_date = request.form['to_date']
        reason = request.form['reason']

        new_entry = {
            'Student Name': name,
            'Room Number': room,
            'From Date': from_date,
            'To Date': to_date,
            'Reason': reason,
            'Hostel Owner': owner_email
        }

        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            pd.DataFrame([new_entry]).to_csv(file_path, index=False)
        else:
            df = pd.read_csv(file_path)
            df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
            df.to_csv(file_path, index=False)

    try:
        df = pd.read_csv(file_path)
        leave_data = df[df['Hostel Owner'] == owner_email].to_dict('records')
    except (FileNotFoundError, pd.errors.EmptyDataError, KeyError):
        leave_data = []

    return render_template('leave_details.html', leave_data=leave_data)
if __name__ == '__main__':
    app.run(debug=True)
