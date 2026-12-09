import re, random
from locust import HttpUser, task, between

import os
PW = os.environ.get('SGR_DEMO_PASSWORD', 'Demo-Sgr-2026!')
COORD = ['/coordinador/', '/coordinador/tablero-personal/', '/coordinador/periodos/', '/coordinador/metas/',
         '/coordinador/ponderaciones/', '/coordinador/informes/', '/coordinador/tendencias/', '/manual/']
FUNC = ['/funcionario/', '/funcionario/actividades/', '/funcionario/juntas/', '/funcionario/vecinos/',
        '/funcionario/cumplimiento/', '/funcionario/agenda_colectiva/', '/manual/']


class Usuario(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        rol = random.choice(['coordinador'] + [f'funcionario{i}' for i in range(1, 9)])
        self.paginas = COORD if rol == 'coordinador' else FUNC
        r = self.client.get('/', name='login GET')
        tok = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', r.text).group(1)
        self.client.post('/', data={'csrfmiddlewaretoken': tok, 'username': f'{rol}@demo.sgr', 'password': PW},
                         headers={'Referer': self.host + '/'}, name='login POST')

    @task
    def navegar(self):
        url = random.choice(self.paginas)
        self.client.get(url, name=url)
