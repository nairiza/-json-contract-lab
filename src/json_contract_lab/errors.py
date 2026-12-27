"""Jerarquia de excepciones defensivas para json-contract-lab."""

from __future__ import annotations


class ContractLabError(Exception):
    """Error base controlado de la aplicacion."""


class InvalidFilePathError(ContractLabError):
    """Se lanza cuando la ruta es vacia, inexistente o no apunta a un archivo."""


class EmptyInputError(ContractLabError):
    """Se lanza cuando un archivo JSON o entrada de texto esta vacia."""


class MalformedJsonError(ContractLabError):
    """Se lanza cuando el contenido no es UTF-8 valido o tiene sintaxis JSON rota."""


class InvalidContractError(ContractLabError):
    """Se lanza cuando la definicion del contrato carece de estructura valida."""
