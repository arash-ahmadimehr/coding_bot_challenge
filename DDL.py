import mysql.connector
from config import *

def drop_n_create_database(db_name):
    conn = mysql.connector.connection.MySQLConnection(**database_config)
    cur = conn.cursor()
    cur.execute(f"create database if not exists {db_name};")
    conn.commit()
    cur.close()
    conn.close()
    print('Database checked/created successfully.')

def create_tables():
    conn = mysql.connector.connection.MySQLConnection(**database_config, database=database_name)
    cur = conn.cursor()
    
    queries = [
        """
        create table if not exists users (
            telegram_id bigint primary key,
            username varchar(255) not null
        );
        """,
        """
        create table if not exists category (
            id int auto_increment primary key,
            name varchar(100) not null
        );
        """,
        """
        create table if not exists tests (
            id int auto_increment primary key,
            category_id INT not null,
            title varchar(255) not null,
            foreign key (category_id) references category(id) on delete cascade
        );
        """,
        """
        create table if not exists questions (
            id int auto_increment primary key,
            test_id int not null,
            question_text text not null,
            code_snippet text,
            option_a varchar(255) not null,
            option_b varchar(255) not null,
            option_c varchar(255) not null,
            option_d varchar(255) not null,
            correct_option enum('A', 'B', 'C', 'D') not null,
            explanation text,
            foreign key (test_id) references tests(id) on delete cascade
        );
        """,
        """
        create table if not exists user_results (
            id int auto_increment primary key,
            telegram_id BIGINT not null,
            test_id INT not null,
            score INT not null,
            total_questions INT not null,
            foreign key (telegram_id) references users(telegram_id) on delete cascade,
            foreign key (test_id) references tests(id) on delete cascade
        );
        """,
        """
        create table if not exists achievements (
            id int auto_increment primary key,
            name varchar(50) not null,
            xp_bonus int DEFAULT 0
        );
        """,
        """
        create table if not exists user_achievements (
            id int auto_increment primary key,
            telegram_id bigint not null,
            achievement_id int not null,

            
            constraint uq_user_achievement unique (telegram_id, achievement_id),

            
            constraint foreign_key_user 
                foreign key (telegram_id) references users(telegram_id) on delete cascade,
            constraint foreign_key_achievement 
                foreign key (achievement_id) references achievements(id) on delete cascade
        ); """
    ]

    for query in queries:
        cur.execute(query)
        
    conn.commit()
    cur.close()
    conn.close()
    print('All tables created successfully.')

if __name__ == '__main__':
    drop_n_create_database(database_name)
    create_tables()