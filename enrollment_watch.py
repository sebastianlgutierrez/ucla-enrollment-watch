import re
from playwright.sync_api import sync_playwright

# Objective: Return True if specified lecture or course is open for enrollment
# Return False if specified lecture or course is closed for enrollment
def run_playwright(url, term, subject, course, lecture=None, discussion=None):
    with sync_playwright() as playwright:
        with playwright.chromium.launch(headless=False) as browser:
            # Load the schedule of classes page
            page = browser.new_page(
                java_script_enabled=True,
                viewport={'width': 1280, 'height': 720}
            )
            page.goto(url)

            # Fetch the class data 
            page.get_by_role('combobox', name='Term:').select_option(label=term)
            page.get_by_role(
                'combobox',
                name='Enter Subject Area (Required)').fill(subject)
            page.get_by_role(
                'option', name=subject).click()
            page.get_by_role(
                'button', name='Go').click()
            
            # Extract the course's details from its wrapper
            course_button = page.get_by_role(
                'button', name=re.compile(rf'^{re.escape(course)}\s+-'))
            button_id = course_button.get_attribute('id')
            if not button_id:
                raise ValueError(f'Course button ID for {course} not found')
            # Extract the child (lecture) elements from course wrapper
            children_id = button_id.removesuffix('-title') + '-children'
            course_button.click()
            course_div = page.locator(f'div#{children_id}')
            lecture_rows = course_div.locator('.data_row.primary-row')
            lecture_rows.first.wait_for(state='visible', timeout=15000)

            # Determine lecture or course availability based on lecture rows
            status = False
            for row in lecture_rows.all():
                lecture_num = row.locator('.sectionColumn .hide-small').inner_text().strip()
                status_text = row.locator('.statusColumn p').inner_text().strip()
                # If lecture is specified, check only matching lecture
                if lecture is not None:
                    if lecture_num == f'Lec {lecture}':
                        status = status_text.strip().startswith('Open')
                        break
                    else:
                        continue
                # Otherwise, update status based on any open lecture
                if status_text.strip().startswith('Open'):
                    status = True
                    break

            page.close()
            return status

def main():
    # Set main variables to scan classes
    URL = 'https://sa.ucla.edu/ro/public/soc'
    TERM = 'Winter 2027'
    SUBJECT = 'Statistics (STATS)'
    COURSE = '100A'
    LECTURE = '1'
    try:
        status = run_playwright(URL, TERM, SUBJECT, COURSE, LECTURE)
        if (LECTURE and status):
            print('Lecture ' + LECTURE + ' of ' + SUBJECT + ' ' + COURSE + ' is open for enrollment.')
        elif (status):
            print(SUBJECT + ' ' + COURSE + ' is open for enrollment.')
        else:
            print(SUBJECT + ' ' + COURSE + ' is currently unavailable for enrollment.')
    except Exception as e:
        print(f'Enrollment status for {SUBJECT} {COURSE} is unknown due to an error: {e}')

if __name__ == "__main__":
    main()
