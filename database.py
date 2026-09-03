import mysql.connector
from config import *
def get_connection():
    return mysql.connector.connect(**database_config,database=database_name)

def check_user_exists(telegram_id):
    connection = get_connection()
    
    user_exists = False
    cursor = connection.cursor(buffered=True)
    query = "select username from users where telegram_id = %s"
    cursor.execute(query, [telegram_id])
    result = cursor.fetchone()
    
    if result is not None:
        user_exists = True
        
    cursor.close()
    connection.close()
    return user_exists

def check_username_taken(username):
    connection = get_connection()

    cursor = connection.cursor(buffered=True)
    user_taken = False
    
    query = "SELECT telegram_id FROM users WHERE username = %s"
    cursor.execute(query, [username])
    result = cursor.fetchone()
    
    cursor.close()
    connection.close()
    
    if result is not None:
        user_taken = True
    return user_taken

def insert_user(telegram_id, username):
    if check_user_exists(telegram_id) == True:
        print("این اکانت تلگرام قبلا ثبت نام کرده است")
        return False  
        
    
    if check_username_taken(username) == True:
        print("این نام کاربری قبلا انتخاب شده است")
        return False
    else:
        connection = get_connection()
        
        try:
            cursor = connection.cursor()
            query = "insert into users (telegram_id, username) values (%s, %s);"
            cursor.execute(query, [telegram_id, username])
            connection.commit() 
            
            print("کاربر با موفقیت ثبت نام شد")
            cursor.close()
            connection.close()
            return True  
            
        except mysql.connector.Error as e:
            print(f"An error occurred: {e}")
            connection.close()
            return False


def get_categories():
    connection = get_connection()
    
    categories = []
    try:
        cursor = connection.cursor(buffered=True)
        
        query = "select name from category;" 
        cursor.execute(query)
        results = cursor.fetchall()
        
        categories = [row[0] for row in results]
        
        cursor.close()
        connection.close()
    except mysql.connector.Error as e:
        print(f"an error occurred: {e}")    
    return categories

def verify_user(telegram_id, username):


    connection = get_connection()
    
    is_verified = False
    cursor = connection.cursor(buffered=True)
    
    
    query = "select * from users where telegram_id = %s and username = %s"
    cursor.execute(query, [telegram_id, username])
    result = cursor.fetchone()
    
    if result is not None:
        is_verified = True
        
    cursor.close()
    connection.close()
    return is_verified


def get_tests_by_category(category_name):
    connection = get_connection()

    cursor = connection.cursor(dictionary=True)
    query = """
        select tests.id, tests.title from tests
        join category on tests.category_id = category.id
        where lower(trim(category.name)) = lower(trim(%s))
        order by tests.id asc;
    """
    cursor.execute(query, (category_name,))
    tests = cursor.fetchall()
    
    cursor.close()
    connection.close()
    return tests


def get_questions_by_test_id(test_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    
    query = "select * from questions where test_id = %s order by id asc;"
    cursor.execute(query, (test_id,))
    questions = cursor.fetchall()
    
    cursor.close()
    connection.close()
    return questions

def save_user_result(telegram_id, test_id, score, total_questions):


    connection = get_connection()
    try:
        cursor = connection.cursor()
        query = """
            insert into user_results (telegram_id, test_id, score, total_questions)
            values (%s, %s, %s, %s);
        """
        cursor.execute(query, (telegram_id, test_id, score, total_questions))
        connection.commit()
        cursor.close()
        connection.close()
        return True
    except mysql.connector.Error as e:
        print(f"an error occurred : {e}")
        connection.close()
        return False


def get_user_stats(telegram_id):
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            select 
                count(id) as total_quizzes,
                sum(score) as total_score,
                sum(total_questions) as total_questions
            from user_results
            where telegram_id = %s
        """
        cursor.execute(query, (telegram_id,))
        result = cursor.fetchone()

        if not result or result['total_quizzes'] == 0 or result['total_questions'] is None:
            return {
                "total_quizzes": 0,
                "total_score": 0,
                "total_questions": 0,
                "accuracy": 0.0
            }

        total_score = int(result['total_score'] or 0)
        total_questions = int(result['total_questions'] or 0)
        accuracy = round((total_score / total_questions) * 100, 1) if total_questions > 0 else 0.0

        return {
            "total_quizzes": result['total_quizzes'],
            "total_score": total_score,
            "total_questions": total_questions,
            "accuracy": accuracy
        }
    finally:
        cursor.close()
        connection.close()

def check_achievements(telegram_id):


    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        # Get user's statistics
        query = """
            SELECT
                COUNT(id) AS total_quizzes,
                COALESCE(SUM(score), 0) AS total_score
            FROM user_results
            WHERE telegram_id = %s
        """

        cursor.execute(query, (telegram_id,))
        stats = cursor.fetchone()

        total_quizzes = stats["total_quizzes"]
        total_score = stats["total_score"]

        # Get achievements the user has not earned yet
        query = """
            SELECT id, name, xp_bonus
            FROM achievements
            WHERE id NOT IN (
                SELECT achievement_id
                FROM user_achievements
                WHERE telegram_id = %s
            )
        """

        cursor.execute(query, (telegram_id,))
        achievements = cursor.fetchall()

        # Check achievement conditions
        for achievement in achievements:

            achievement_id = achievement["id"]

            # 1 آزمون
            if achievement_id == 1 and total_quizzes >= 1:
                query = """
                    INSERT INTO user_achievements
                    (telegram_id, achievement_id)
                    VALUES (%s, %s)
                """
                cursor.execute(query, (telegram_id, achievement_id))

            # 5 آزمون
            elif achievement_id == 2 and total_quizzes >= 5:
                query = """
                    INSERT INTO user_achievements
                    (telegram_id, achievement_id)
                    VALUES (%s, %s)
                """
                cursor.execute(query, (telegram_id, achievement_id))

            # 10 آزمون
            elif achievement_id == 3 and total_quizzes >= 10:
                query = """
                    INSERT INTO user_achievements
                    (telegram_id, achievement_id)
                    VALUES (%s, %s)
                """
                cursor.execute(query, (telegram_id, achievement_id))

            # 10 جواب درست
            elif achievement_id == 4 and total_score >= 10:
                query = """
                    INSERT INTO user_achievements
                    (telegram_id, achievement_id)
                    VALUES (%s, %s)
                """
                cursor.execute(query, (telegram_id, achievement_id))

            # 50 جواب درست
            elif achievement_id == 5 and total_score >= 50:
                query = """
                    INSERT INTO user_achievements
                    (telegram_id, achievement_id)
                    VALUES (%s, %s)
                """
                cursor.execute(query, (telegram_id, achievement_id))

        connection.commit()

        # Get ALL achievements earned by the user
        query = """
            SELECT
                achievements.id,
                achievements.name,
                achievements.xp_bonus
            FROM user_achievements
            JOIN achievements
                ON user_achievements.achievement_id = achievements.id
            WHERE user_achievements.telegram_id = %s
        """

        cursor.execute(query, (telegram_id,))
        earned_achievements = cursor.fetchall()

        print("EARNED:", earned_achievements)

        cursor.close()
        connection.close()

        return earned_achievements

    except mysql.connector.Error as e:
        print(f"An error occurred: {e}")
        connection.close()
        return
