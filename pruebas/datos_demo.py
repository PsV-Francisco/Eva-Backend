"""Datos de demostración para el ambiente local de pruebas.

NO ejecutar en producción: crea usuarios con una contraseña conocida.
Uso: DB_ENGINE=mysql DB_NAME=... python pruebas/datos_demo.py
"""
import os, sys
from datetime import date, datetime, timedelta
sys.path.insert(0, os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.core.files.base import ContentFile
from django.utils import timezone
from AdminApp.models import Cargo, Delegacion, ParametroSistema, UsuarioCargo, UsuarioDelegacion
from CoordinadorApp.models import Desempeno, Item, Periodo
from DelegadoApp.models import Agenda, Compromiso
from FuncionarioApp.models import JuntaVecino, Registro, Subtipo, Territorio, Tipo, Vecino
from SupervisorApp.models import Evidencia
from django.contrib.auth import get_user_model

U = get_user_model()


def rut(n):
    s, m = 0, 2
    for d in reversed(str(n)):
        s += int(d) * m; m = 2 if m == 7 else m + 1
    dv = 11 - s % 11
    return f"{n}-{'0' if dv == 11 else 'K' if dv == 10 else dv}"

PW = os.environ.get('SGR_DEMO_PASSWORD', 'Demo-Sgr-2026!')

if U.objects.filter(email='admin@demo.sgr').exists():
    print('ya sembrado'); sys.exit(0)
from django.db import transaction
_atomic = transaction.atomic(); _atomic.__enter__()

cargos = {n: Cargo.objects.get_or_create(nombre=n)[0] for n in
          ('administrador', 'coordinador', 'delegado', 'supervisor', 'funcionario', 'consulta', 'encargado social')}
d1 = Delegacion.objects.create(nombre='Avenida del Mar')
d2 = Delegacion.objects.create(nombre='La Pampa')
t1 = Territorio.objects.create(nombre='Sector El Faro', delegacion=d1)
t2 = Territorio.objects.create(nombre='Sector Cuatro Esquinas', delegacion=d1)
t3 = Territorio.objects.create(nombre='Sector Los Aromos', delegacion=d2)


def user(email, cargo, delegs=(), first='', last=''):
    u = U.objects.create_user(email=email, password=PW, first_name=first, last_name=last)
    if hasattr(u, 'requiere_cambio_password'):
        u.requiere_cambio_password = False
        u.save(update_fields=['requiere_cambio_password'])
    UsuarioCargo.objects.create(usuario=u, cargo=cargos[cargo])
    for d in delegs:
        UsuarioDelegacion.objects.create(usuario=u, delegacion=d)
    return u


admin = user('admin@demo.sgr', 'administrador', first='Ana', last='Admin')
coord = user('coordinador@demo.sgr', 'coordinador', first='Marcelo', last='Coordinador')
deleg = user('delegado@demo.sgr', 'delegado', [d1], 'Delia', 'Delegada')
sup = user('supervisor@demo.sgr', 'supervisor', [d1], 'Sergio', 'Supervisor')
consulta = user('consulta@demo.sgr', 'consulta', first='Carla', last='Consulta')
social = user('social@demo.sgr', 'encargado social', [d1], 'Sonia', 'Social')
funcs = [user(f'funcionario{i}@demo.sgr', 'funcionario', [d1 if i < 5 else d2], f'Funcionario{i}', 'Demo') for i in range(1, 9)]
admin.is_staff = True; admin.save(update_fields=['is_staff'])

for key, value in ((ParametroSistema.Clave.UMBRAL_ROJO, 60), (ParametroSistema.Clave.UMBRAL_AMBAR, 80),
                   (ParametroSistema.Clave.TOPE_CUMPLIMIENTO, 120), (ParametroSistema.Clave.UMBRAL_DELEGACION, 80)):
    ParametroSistema.objects.update_or_create(clave=key, defaults={'valor': value})

hoy = timezone.localdate()
cerrado = Periodo.objects.create(nombre='3er Trimestre 2026', fecha_inicio=date(2026, 7, 1), fecha_fin=date(2026, 9, 30), estado=Periodo.Estado.CERRADO)
abierto = Periodo.objects.create(nombre='4to Trimestre 2026', fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31), estado=Periodo.Estado.ABIERTO)
items = [Item.objects.create(nombre=n) for n in ('Gestión de Vecinos', 'Atención Social', 'Terreno y Operativos')]
tipos = []
for n, subs in (('Reunión', ('Junta de vecinos', 'Mesa técnica')), ('Ayuda Social', ('Visita domiciliaria', 'Entrega de beneficio')), ('Operativo', ('Limpieza', 'Fiscalización'))):
    t = Tipo.objects.create(nombre=n); tipos.append((t, [Subtipo.objects.create(nombre=s, tipo=t) for s in subs]))

juntas = []
for i, (nombre, terr, dl) in enumerate((('Junta de Vecinos El Faro', t1, d1), ('Club Deportivo Cuatro Esquinas', t2, d1), ('Junta de Vecinos Los Aromos', t3, d2))):
    juntas.append(JuntaVecino.objects.create(nombre=nombre, domicilio_legal=f'Calle {i + 1} #12{i}', fecha_constitucion=date(2010 + i, 3, 15),
                                             numero_rpj=100 + i, fecha_ingreso=date(2010 + i, 5, 2), numero_registro=200 + i, delegacion=dl, territorio=terr))
for i in range(12):
    j = juntas[i % 3]
    Vecino.objects.create(rut=rut(10000000 + i * 7919), nombre=f'Vecino{i}', apellido='Demo', telefono='+56900000000', email=f'vecino{i}@demo.sgr',
                          direccion=f'Pasaje {i}', territorio=j.territorio, delegacion=j.delegacion, junta_vecino=j)

for idx, f in enumerate(funcs):
    for per in (cerrado, abierto):
        for k, it in enumerate(items):
            Desempeno.objects.create(usuario=f, item=it, periodo=per, meta=4 + k, ponderacion=(40, 30, 30)[k])
    # registros: variado para que haya verde/ámbar/rojo
    n_reg = (idx % 4) * 3 + 1
    for r in range(n_reg):
        it = items[r % 3]; t, subs = tipos[r % 3]
        per = abierto if r % 2 == 0 else cerrado
        f_reg = (date(2026, 10, 5) if per == abierto else date(2026, 8, 5)) + timedelta(days=r)
        ev = None
        estado = Registro.Estado.VALIDADA if r % 3 else Registro.Estado.PENDIENTE
        if r % 2 == 0:
            ev = Evidencia.objects.create(archivo=ContentFile(b'%PDF-1.4 demo', name=f'demo_{idx}_{r}.pdf'),
                                          estado=Evidencia.Estado.APROBADA if estado == Registro.Estado.VALIDADA else Evidencia.Estado.PENDIENTE)
        Registro.objects.create(fecha=f_reg, item=it, periodo=per, descripcion=f'Actividad demo {idx}-{r}', autor=f,
                                tipo=t, subtipo=subs[r % 2], estado=estado, evidencia=ev)

agenda = Agenda.objects.create(delegacion=d1, periodo=abierto)
for i in range(4):
    t, subs = tipos[i % 3]
    c = Compromiso.objects.create(agenda=agenda, descripcion=f'Compromiso demo {i}', tipo=t, subtipo=subs[0],
                                  fecha_solicitud=timezone.make_aware(datetime(2026, 11, 3 + i, 9)),
                                  fecha_compromiso=timezone.make_aware(datetime(2026, 12, 15 + i, 9)))
    c.responsable.add(funcs[i])
print('ok', U.objects.count(), 'usuarios', Registro.objects.count(), 'registros')
_atomic.__exit__(None, None, None)
