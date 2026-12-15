# Install --- pip install streamlit
#run using -- streamlit run grade_app.py

import streamlit as st

# Page title
st.title("Student Grade Manager")


# Grade Function
def get_grade(mark):
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "F"


# Session State
if "students" not in st.session_state:
    st.session_state.students = []


# Student Form
with st.form("add_student_form"):
    name = st.text_input("Student Name")
    mark = st.number_input(
        "Student Mark",
        min_value=0,
        max_value=100,
        step=1
    )

    submitted = st.form_submit_button("Add Student")

    if submitted:
        grade = get_grade(mark)

        st.session_state.students.append({
            "Name": name,
            "Mark": mark,
            "Grade": grade
        })

        st.success(f"{name} added successfully!")


# Display Table
if st.session_state.students:

    st.subheader("Student Records")

    st.table(st.session_state.students)

    marks = [student["Mark"] for student in st.session_state.students]

    average_mark = round(sum(marks) / len(marks), 2)
    highest_mark = max(marks)
    lowest_mark = min(marks)

    col1, col2, col3 = st.columns(3)

    col1.metric("Average", average_mark)
    col2.metric("Highest", highest_mark)
    col3.metric("Lowest", lowest_mark)