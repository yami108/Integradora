"""Ejecutar UNA vez: crea al primer ADMINISTRADOR (personal + usuario)."""
from getpass import getpass

from models.personal_model import Personal, PersonalModel
from models.usuario_model import UsuarioModel

if __name__ == "__main__":
    print("== Alta del primer Administrador ==")
    
    p = Personal(
        tipo_personal="DIRECTIVO",
        nombre=input("Nombre: "), primer_apellido=input("Primer apellido: "),
        segundo_apellido=input("Segundo apellido (opcional): ") or None,
        curp=input("CURP (18): "), rfc=input("RFC: "))
    id_personal = PersonalModel().crear(p)
    id_usuario = UsuarioModel().crear(id_personal, input("Usuario: "), getpass("Contraseña (mín. 8): "),
                                      "ADMINISTRADOR")
    print(f"Listo. id_usuario = {id_usuario}")