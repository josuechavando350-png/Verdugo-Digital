"""Pronóstico con conducta temprana: probabilidad de que cada variante tenga la
tasa más alta y alcance necesario para ver una diferencia. Estadística sobre los
conteos que entrega quien llama; no es neuroforecasting ni predicción de ventas."""
import math
from ..common import VerdugoError, fields
from .conocimiento import cargar
from .texto import porcentaje, redondear

PUNTOS = 400
ANCHO = 10.0
EPS = 1e-12
_A = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
      1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
_B = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
      6.680131188771972e+01, -1.328068155288572e+01)
_C = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
      -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
_D = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)


def normal_inversa(p):
    """Cuantil de la normal estándar (algoritmo de Acklam, error relativo ~1e-9)."""
    if not 0 < p < 1:
        raise VerdugoError('La probabilidad debe estar entre 0 y 1')
    if p < 0.02425:
        q = math.sqrt(-2 * math.log(p))
        return ((((((_C[0]*q + _C[1])*q + _C[2])*q + _C[3])*q + _C[4])*q + _C[5]) /
                ((((_D[0]*q + _D[1])*q + _D[2])*q + _D[3])*q + 1))
    if p > 1 - 0.02425:
        q = math.sqrt(-2 * math.log(1 - p))
        return -((((((_C[0]*q + _C[1])*q + _C[2])*q + _C[3])*q + _C[4])*q + _C[5]) /
                 ((((_D[0]*q + _D[1])*q + _D[2])*q + _D[3])*q + 1))
    q = p - 0.5
    r = q * q
    return ((((((_A[0]*r + _A[1])*r + _A[2])*r + _A[3])*r + _A[4])*r + _A[5]) * q /
            (((((_B[0]*r + _B[1])*r + _B[2])*r + _B[3])*r + _B[4])*r + 1))


def _malla(parametros):
    puntos = []
    for a, b in parametros:
        media = a / (a + b)
        desviacion = math.sqrt(a * b / ((a + b) * (a + b) * (a + b + 1)))
        bajo, alto = max(EPS, media - ANCHO * desviacion), min(1 - EPS, media + ANCHO * desviacion)
        for t in range(PUNTOS):
            puntos.append(bajo + (alto - bajo) * t / (PUNTOS - 1))
    puntos.sort()
    malla = [puntos[0]]
    for x in puntos[1:]:
        if x > malla[-1]:
            malla.append(x)
    return malla


def _curvas(a, b, malla):
    """Densidad y acumulada de Beta(a, b) sobre la malla, normalizadas por trapecios."""
    logs = [(a - 1) * math.log(x) + (b - 1) * math.log(1 - x) for x in malla]
    tope = max(logs)
    densidad = [math.exp(v - tope) for v in logs]
    acumulada = [0.0]
    for k in range(1, len(malla)):
        acumulada.append(acumulada[-1] + (densidad[k - 1] + densidad[k]) / 2 * (malla[k] - malla[k - 1]))
    total = acumulada[-1]
    return [d / total for d in densidad], [c / total for c in acumulada]


def _cuantil(malla, acumulada, q):
    for k in range(1, len(malla)):
        if acumulada[k] >= q:
            tramo = acumulada[k] - acumulada[k - 1]
            parte = (q - acumulada[k - 1]) / tramo if tramo > 0 else 0
            return malla[k - 1] + parte * (malla[k] - malla[k - 1])
    return malla[-1]


def probabilidades(parametros):
    """Probabilidad de que cada Beta(a, b) sea la mayor; también devuelve intervalos al 95 %."""
    malla = _malla(parametros)
    curvas = [_curvas(a, b, malla) for a, b in parametros]
    crudas, intervalos = [], []
    for i, (densidad, acumulada) in enumerate(curvas):
        valores = []
        for k in range(len(malla)):
            v = densidad[k]
            for j, (_, otra) in enumerate(curvas):
                if j != i:
                    v *= otra[k]
            valores.append(v)
        crudas.append(sum((valores[k - 1] + valores[k]) / 2 * (malla[k] - malla[k - 1]) for k in range(1, len(malla))))
        intervalos.append((_cuantil(malla, acumulada, 0.025), _cuantil(malla, acumulada, 0.975)))
    total = sum(crudas)
    return [c / total for c in crudas], intervalos


def _entero(valor, nombre, minimo, maximo):
    if type(valor) is not int or not minimo <= valor <= maximo:
        raise VerdugoError('%s debe ser un entero entre %d y %d' % (nombre, minimo, maximo))
    return valor


def _fraccion(valor, nombre, minimo, maximo):
    if type(valor) not in (int, float) or not minimo <= valor <= maximo:
        raise VerdugoError('%s debe estar entre %s y %s' % (nombre, minimo, maximo))
    return valor


def comparar(solicitud):
    fields(solicitud, ('variantes',), ('umbral', 'minimo'))
    textos = cargar('plan')['pronostico']
    variantes = solicitud['variantes']
    if not isinstance(variantes, list) or not 2 <= len(variantes) <= 6:
        raise VerdugoError('Se comparan de 2 a 6 variantes')
    umbral = _fraccion(solicitud.get('umbral', textos['umbral']), 'umbral', 0.8, 0.999)
    minimo = _entero(solicitud.get('minimo', textos['minimo']), 'minimo', 1, 10**9)
    nombres, parametros = [], []
    for v in variantes:
        fields(v, ('nombre', 'exitos', 'total'))
        nombre = v['nombre']
        if not isinstance(nombre, str) or not nombre.strip() or len(nombre) > 40 or nombre in nombres:
            raise VerdugoError('Cada variante necesita un nombre único de hasta 40 caracteres')
        total = _entero(v['total'], 'total', 0, 10**9)
        exitos = _entero(v['exitos'], 'exitos', 0, total)
        nombres.append(nombre)
        parametros.append((1 + exitos, 1 + total - exitos))
    probas, intervalos = probabilidades(parametros)
    filas, mejor = [], 0
    for i, v in enumerate(variantes):
        if probas[i] > probas[mejor]:
            mejor = i
        filas.append({'nombre': v['nombre'], 'exitos': v['exitos'], 'total': v['total'],
                      'tasa': redondear(v['exitos'] / v['total'], 5) if v['total'] else None,
                      'intervalo': [redondear(intervalos[i][0], 5), redondear(intervalos[i][1], 5)],
                      'probabilidad_mejor': redondear(probas[i], 4)})
    medias = [a / (a + b) for a, b in parametros]
    segunda = max(m for i, m in enumerate(medias) if i != mejor)
    p = probas[mejor]
    if any(v['total'] < minimo for v in variantes):
        decision = 'faltan-datos'
    elif p >= umbral:
        decision = 'ganadora'
    elif p >= textos['ventaja']:
        decision = 'ventaja'
    else:
        decision = 'sin-diferencia'
    entero = math.floor(p * 100 + 0.5)
    mensaje = (textos['mensajes'][decision].replace('{mejor}', nombres[mejor])
               .replace('{p}', 'más de 99' if entero >= 100 else str(entero)).replace('{minimo}', str(minimo)))
    return {'variantes': filas, 'mejor': nombres[mejor], 'probabilidad': redondear(p, 4),
            'mejora_relativa': redondear((medias[mejor] - segunda) / segunda, 4),
            'decision': decision, 'mensaje': mensaje, 'umbral': umbral, 'minimo': minimo, 'nota': textos['nota']}


def muestra(solicitud):
    fields(solicitud, ('tasa_base', 'mejora_relativa'), ('potencia', 'confianza'))
    p1 = _fraccion(solicitud['tasa_base'], 'tasa_base', 0.0001, 0.9)
    mejora = _fraccion(solicitud['mejora_relativa'], 'mejora_relativa', 0.01, 10)
    potencia = _fraccion(solicitud.get('potencia', 0.8), 'potencia', 0.5, 0.99)
    confianza = _fraccion(solicitud.get('confianza', 0.95), 'confianza', 0.8, 0.99)
    p2 = p1 * (1 + mejora)
    if p2 >= 1:
        raise VerdugoError('La tasa objetivo no puede llegar a 100 por ciento')
    za, zb = normal_inversa(1 - (1 - confianza) / 2), normal_inversa(potencia)
    media = (p1 + p2) / 2
    n = math.ceil((za * math.sqrt(2 * media * (1 - media)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
                  / ((p2 - p1) * (p2 - p1)))
    mensaje = (cargar('plan')['pronostico']['muestra'].replace('{p1}', porcentaje(p1))
               .replace('{p2}', porcentaje(p2)).replace('{n}', str(n)))
    return {'por_variante': n, 'total': 2 * n, 'tasa_base': p1, 'tasa_objetivo': redondear(p2, 5),
            'potencia': potencia, 'confianza': confianza, 'mensaje': mensaje}
