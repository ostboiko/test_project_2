"""Contains logic to retrieve users info"""
from lark.exceptions import UnexpectedToken

from models.application import Users
from modules.db import sqlalchemy_filter_expressions as sql_fe


def parse_filters(filters_str):
    if isinstance(filters_str, str) and filters_str:
        parser = sql_fe.parser.FilterParser()
        try:
            ast = parser.parse(filters_str)
        except UnexpectedToken:
            ast = None
    else:
        ast = None
    return ast


def get_users(session_factory, filter_str=None, to_dict=False):
    """Returns all users matching the given conditions"""
    filter_ast = parse_filters(filters_str=filter_str)

    session = session_factory()
    try:
        query = session.query(Users)
        if filter_ast:
            fb = sql_fe.filters.SQLAlchemyFilterBuilder()
            filters = fb.build_filter(filter_ast, Users)
            query = query.filter(filters)
        res = query.all()
    finally:
        session.close()


    return list(map(lambda x: x.to_dict(), res)) if to_dict else res


def get_inactive_users(session_factory, to_dict=False):
    """Get list of inactive users"""
    return get_users(session_factory, filter_str="active:eq:N", to_dict=to_dict)


def get_active_users(session_factory, to_dict=False):
    """Get list of active categories"""
    return get_users(session_factory, filter_str="active:eq:Y", to_dict=to_dict)


def get_admin_users(session_factory, to_dict=False):
    """Get list of active categories"""
    return get_users(session_factory, filter_str="active:eq:Y and admin:eq:Y", to_dict=to_dict)