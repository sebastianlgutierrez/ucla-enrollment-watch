import re
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# Objective: Return True if specified lecture or course is open for enrollment
# Return False if specified lecture or course is closed for enrollment
def run_playwright(url, term, subject, course, lecture=None, discussion=None):
    with sync_playwright() as playwright:
        with playwright.chromium.launch(headless=False, slow_mo=1500) as browser:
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
            selected_lecture = None
            for row in lecture_rows.all():
                lecture_num = row.locator('.sectionColumn .hide-small').inner_text().strip()
                status_text = row.locator('.statusColumn p').inner_text().strip()
                # If lecture is specified, check only matching lecture
                if lecture is not None:
                    if lecture_num == f'Lec {lecture}':
                        if discussion is not None:
                            selected_lecture = row
                        else:
                            status = status_text.strip().startswith('Open')
                        break
                    else:
                        continue
                # Otherwise, update status based on any open lecture
                if status_text.strip().startswith('Open'):
                    status = True
                    break

            # Determine discussion section availability based on lecture rows
            if discussion is not None and selected_lecture is not None:
                selected_lecture.locator('.toggle button').click()
                ## NOTE ##
                ## More efficient way to select for discussion_div using 2 page.locator()s
                ## in commit 725d395: https://github.com/sebastianlgutierrez/ucla-enrollment-watch/blob/725d39511d64637368c782ec28d7044c2c75509c/enrollment_watch.py
                ## see on line 29 in browser
                class_id = selected_lecture.get_attribute('id')
                class_div = selected_lecture.locator(f'[id="{class_id}-children"]')
                # For a specified discussion, we only select a distinct discussion locator
                discussion_link = page.get_by_role('link', name=f'Dis {discussion}', exact=True).filter(has_text=re.compile(rf'^Dis {re.escape(str(discussion))}$'))
                discussion_div = class_div.locator('.data_row.secondary-row').filter(has=discussion_link)
                discussion_div.wait_for(state='visible', timeout=15000)
                # Extract status from discussion div
                status_text = discussion_div.locator('.statusColumn p').inner_text()
                status = status_text.strip().startswith('Open')
            
            page.close()
            return status

def main():

    # Set main variables to scan classes
    URL = 'https://sa.ucla.edu/ro/public/soc'
    TERM = 'Winter 2027'
    SUBJECT = 'Statistics (STATS)'
    COURSE = '100A'
    LECTURE = '1'
    DISCUSSION = '1B'
    try:
        try:
            status = run_playwright(URL, TERM, SUBJECT, COURSE, LECTURE, DISCUSSION)
        except PlaywrightTimeoutError as e:
            status = run_playwright(URL, TERM, SUBJECT, COURSE, LECTURE, DISCUSSION)
        if (DISCUSSION and LECTURE and status):
            print('Discussion ' + DISCUSSION + ' of ' + SUBJECT + ' ' + COURSE + ' is open for enrollment.')
        elif (LECTURE and status):
                    print('Lecture ' + LECTURE + ' of ' + SUBJECT + ' ' + COURSE + ' is open for enrollment.')
        elif (status):
            print(SUBJECT + ' ' + COURSE + ' is open for enrollment.')
        else:
            print(SUBJECT + ' ' + COURSE + ' is currently unavailable for enrollment.')
    except Exception as e:
        print(f'Enrollment status for {SUBJECT} {COURSE} is unknown due to an error: {e}')

if __name__ == "__main__":
    main()
