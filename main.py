import sys
from modules.common import utils as ut
from modules.config import Settings
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from models.application import Users
from models.common import DECLARATIVE_BASE
from modules.cache import lru_expire as lrue

import random
import time
from pathlib2 import Path
from modules.logger import get_logger
from tests.fixtures import UserFactory

from queries.application import get_active_users, get_inactive_users, get_admin_users
from modules.elapsed_time import elapsed_timer
from flask import Flask, jsonify

flask_app = Flask(__name__)


class TestApp(object):
    """Main Logic implementation"""

    def __init__(self):
        self._config = None
        self._db_engine = None
        self._session_factory = None

        self._logger = None
        self._configured = False

    def _load_config(self, force=False):
        if self._config is None or force:
            self._config = Settings()

    def _create_engine(self):
        if self._config is None:
            raise RuntimeError(
                "Call load config before"
            )
        if self._db_engine is None:
            self._db_engine = create_engine(
                self._config.db.uri,
                echo=True
            )
            self._logger.debug("Created Database Engine")

    def _log_sql(self, conn, cursor, statement, parameters, context, executemany):
        self._logger.info(
            "sql_query",
            statement=statement,
            parameters=parameters,
            executemany=executemany
        )

    def _log_sql_complete(self, conn, cursor, statement, parameters, context, executemany):
        self._logger.info(
            "sql_query_complete",
            statement=statement
        )

    def _register_listeners(self):
        if self._db_engine is None:
            raise RuntimeError(
                "Call create_engine before"
            )
        event.listen(self._db_engine, "before_cursor_execute", self._log_sql)
        event.listen(self._db_engine, "after_cursor_execute", self._log_sql_complete)


    def _init_db(self):
        if self._db_engine is None:
            self._logger.error(
                "Cannot initialize database. Call create_engine before"
            )
        else:
            DECLARATIVE_BASE.metadata.create_all(self.engine)


    @property
    def engine(self):
        self._create_engine()
        return self._db_engine

    def _create_db_session_factory(self):
        if self._db_engine is None:
            raise RuntimeError(
                "Call create_engine before"
            )
        if self._session_factory is None:
            self._session_factory = sessionmaker(bind=self.engine)
            self._logger.debug("Created Database Session Factory")

    def _create_logger(self):
        if self._config is None:
            raise RuntimeError(
                "Call load config before"
            )

        if self._logger is None:
            self._logger = get_logger(
                log_file=self._config.logger.file,
                enable_stdout=self._config.logger.config.use_stdout,
                log_level=self._config.logger.config.level,
                timestamp_format=self._config.logger.config.timestamp_format,
                log_format=self._config.logger.config.log_format,
                use_colors=self._config.logger.config.coloring,
            )

    def setup(self):
        """Used to perform setup tasks"""
        ut.initialize_application()
        self._load_config()
        self._create_logger()
        self._create_engine()
        self._create_db_session_factory()
        self._register_listeners()
        self._init_db()
        self._configured = True


    def delete_database(self):
      if not self._configured:
        return
        db_fl = Path(self._config.db.absolute_db_path)
        try:
            db_fl.unlink()
            self._logger.debug(
                "Database '{}' deleted successfully".format(db_fl)
            )
        except FileNotFoundError:
            self._logger.error(
                "The database file '{}' does not exist.".format(db_fl)
            )
        except PermissionError:
            self._logger.error(
                "Permission denied to delete the database '{}'.".format(db_fl)
            )

    def teardown(self):
        self.delete_database()

    def populate_users_in_db(self, count=10000, batch_size=1000):
        """Fill-in users data in application db"""
        if not self._configured:
            raise RuntimeError(
                "Application Setup must be called before"
            )

        if batch_size > count:
            batch_size = count

        session = self._session_factory()
        try:
            start_index = session.query(Users).count()

            self._logger.info(
                "User populating: Generate {} users".format(count)
            )

            for i in range(0, count, batch_size):
                users = []
                for j in range(min(batch_size, count - i)):
                    user = UserFactory.build()
                    user.userid = "user_{}".format(start_index + i + j)
                    users.append(user)

                session.bulk_save_objects(users)
                session.commit()

                self._logger.debug(
                    "User populating: Inserted {} users...".format(i + len(users))
                )

            self._logger.info(
                "Successfully created {} users!".format(count)
            )

        except Exception:
            session.rollback()
            raise

        finally:
            session.close()



    def get_users(self, execution_count=100):
      start_time = time.time()

      session = self._session_factory()
      try:
          users = session.query(Users).filter(Users.active == 'N').all()
      finally:
          session.close()

      for _ in range(execution_count):
          _ = len(users)

      execution_time = time.time() - start_time

      self._logger.info(
          "Retrieved users '{}' times".format(execution_count),
          execution_time=execution_time
      )



def main():
    logger = get_logger(
        log_file=Path('./logs').joinpath("application").resolve(),
        enable_stdout=True,
        log_level="DEBUG",
        use_colors=True,
    )

    app = TestApp()
    try:
        app.setup()
        app.populate_users_in_db(batch_size=100)
        app.get_users(execution_count=100)
    except RuntimeError as err:
        logger.exception(
            "Can not run application due to the error '{}'".format(err)
        )
        return 1
    else:
        return 0
    finally:
        app.teardown()



@flask_app.route("/users/active", methods=["GET"])
def get_active_users_endpoint():
    session = app._session_factory()
    try:
        users = session.query(Users).filter(Users.active == 'Y').all()
        result = []
        for u in users:
            result.append({
                "id": u.id,
                "userid": u.userid,
                "surname": u.surname,
                "forename": u.forename,
                "active": u.active,
                "admin": u.admin,
            })
        return jsonify(result)
    finally:
        session.close()



if __name__ == "__main__":
    main()
    flask_app.run(debug=True)
