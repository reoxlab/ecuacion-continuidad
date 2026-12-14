"""Pruebas físicas y numéricas de la simulación 1D de continuidad."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pytest

from ecuacion_continuidad.continuidad import (
    LINEAS_NUCLEO_TECNICO,
    ParametrosGas,
    ParametrosTobera,
    UMBRAL_ERROR_BALANCE_MASA_GAS,
    UMBRAL_ERROR_COCIENTE_VELOCIDAD,
    UMBRAL_ERROR_ESTACIONARIO_GAS,
    UMBRAL_ERROR_VOLUMEN_AGUA,
    area_tubo,
    formatear_cientifico_coma,
    formatear_coma,
    simular_agua_incompresible,
    simular_gas_compresible,
    simular_gas_estacionario,
    velocidad_agua_1d,
)

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]


def test_geometria_tobera_y_cociente_areas() -> None:
    """Comprueba diámetros (0,20 m y 0,10 m) y cociente exacto de áreas igual a 4.

    Qué hace:
        Evalúa `ParametrosTobera` y el perfil `area_tubo(x)` en entrada y garganta.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Verifica también el modo recto (`factor_estrechamiento=0,0`) usado en la
        fase de referencia.
    """
    tobera = ParametrosTobera()
    assert tobera.diametro_entrada_m == pytest.approx(0.20, abs=1e-12)
    assert tobera.diametro_garganta_m == pytest.approx(0.10, abs=1e-12)
    assert tobera.cociente_areas == pytest.approx(4.0, abs=1e-12)

    a_ent = float(area_tubo(0.0, tobera, factor_estrechamiento=1.0))
    a_gar = float(area_tubo(tobera.longitud_m, tobera, factor_estrechamiento=1.0))
    assert a_ent / a_gar == pytest.approx(4.0, rel=1e-12)

    a_recto = area_tubo(np.linspace(0.0, tobera.longitud_m, 50), tobera, factor_estrechamiento=0.0)
    assert np.allclose(a_recto, tobera.area_entrada_m2, rtol=1e-12)


def test_agua_cociente_velocidades_igual_cociente_areas() -> None:
    """Verifica `v₂ / v₁ == A₁ / A₂` y `A(x)·v(x) = Q` en agua incompresible.

    Qué hace:
        Corre `simular_agua_incompresible` y comprueba que el cociente de
        velocidades medido coincide con el cociente geométrico de áreas dentro
        del umbral declarado.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Comprueba además la invarianza del caudal `Q = A(x) v(x)` en 200 puntos.
    """
    res = simular_agua_incompresible()
    err_coc = abs(res.cociente_velocidades_medido - res.cociente_areas_real) / res.cociente_areas_real
    assert err_coc < UMBRAL_ERROR_COCIENTE_VELOCIDAD
    assert res.cociente_velocidades_medido == pytest.approx(4.0, rel=UMBRAL_ERROR_COCIENTE_VELOCIDAD)

    xs = np.linspace(0.0, ParametrosTobera().longitud_m, 200)
    caudales = area_tubo(xs) * velocidad_agua_1d(xs, res.caudal_m3_s)
    assert np.max(np.abs(caudales - res.caudal_m3_s) / res.caudal_m3_s) < 1e-12


def test_agua_conservacion_volumen_tapon_medido() -> None:
    """Verifica conservación del volumen del tapón advectado y estiramiento 4×.

    Qué hace:
        Comprueba que el volumen integrado entre `x_cola(t)` y `x_frente(t)` se
        mantiene constante por debajo del umbral declarado y que el tapón se
        estira 4 veces al cruzar hacia la garganta.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Exige explícitamente que el tapón finalice completamente dentro de la
        garganta (`x_cola >= 1,20 m`) para que el estiramiento 4× sea real.
    """
    tobera = ParametrosTobera()
    res = simular_agua_incompresible(tobera=tobera)
    assert res.error_rel_volumen_max < UMBRAL_ERROR_VOLUMEN_AGUA
    assert res.x_cola_m[-1] >= tobera.x_fin_estrechamiento_m
    assert res.x_frente_m[-1] <= tobera.longitud_m
    assert res.factor_estiramiento_medido == pytest.approx(4.0, rel=1e-6)


def test_gas_conservacion_masa_caja_transitoria() -> None:
    """Verifica el balance de masa de la caja en volúmenes finitos upwind 1D.

    Qué hace:
        Ejecuta `simular_gas_compresible` con pulsos y oleada de bomba, exige
        estabilidad CFL (`< 1`), variación física real de la masa interior y
        error relativo de balance inferior al umbral declarado.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Comprueba también que la masa dentro del tubo realmente sube y baja
        durante la oleada (>20 %) para descartar un caso estacionario trivial.
    """
    res = simular_gas_compresible()
    assert res.cfl_max < 1.0
    assert res.error_rel_balance_max < UMBRAL_ERROR_BALANCE_MASA_GAS
    variacion_rel = (float(np.max(res.masa_dentro_kg)) - float(np.min(res.masa_dentro_kg))) / float(
        res.masa_dentro_kg[0]
    )
    assert variacion_rel > 0.20


def test_gas_estacionario_rho_a_v_constante() -> None:
    """Verifica `ρ₁ A₁ v₁ = ρ₂ A₂ v₂` en el régimen estacionario compresible.

    Qué hace:
        Corre `simular_gas_estacionario` desde una condición inicial fuera de
        equilibrio y valida que el flujo másico converge a un valor constante en
        la entrada, la garganta y todo el dominio.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        En la garganta subsónica la densidad medida (`~0,96 kg/m³`) es menor
        que en la entrada (`1,20 kg/m³`), pero el producto `ρ A v` se conserva.
    """
    est = simular_gas_estacionario()
    assert est.rho_garganta_kg_m3 < est.rho_entrada_kg_m3
    assert est.error_rel_estacionario_garganta < UMBRAL_ERROR_ESTACIONARIO_GAS
    assert est.error_rel_estacionario_max_dominio < UMBRAL_ERROR_ESTACIONARIO_GAS


def test_mediciones_json_coherentes_con_simulacion() -> None:
    """Comprueba que `out/mediciones.json` existe y refleja mediciones reales.

    Qué hace:
        Lee el JSON generado en el repositorio y contrasta sus valores contra
        una ejecución viva de `simular_agua_incompresible`, `simular_gas_compresible`
        y `simular_gas_estacionario`.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Impide que existan cifras manuales desfasadas entre el código y el JSON.
    """
    ruta_json = RAIZ_PROYECTO / "out" / "mediciones.json"
    assert ruta_json.is_file(), f"Falta el JSON de mediciones en {ruta_json}"
    datos = json.loads(ruta_json.read_text(encoding="utf-8"))

    agua = simular_agua_incompresible()
    gas = simular_gas_compresible()
    est = simular_gas_estacionario()

    assert datos["parametros_tobera"]["cociente_areas"] == pytest.approx(4.0, abs=1e-12)
    assert datos["agua"]["cociente_velocidades_medido"] == pytest.approx(
        agua.cociente_velocidades_medido, rel=1e-12
    )
    assert datos["agua"]["error_rel_volumen_max"] == pytest.approx(
        agua.error_rel_volumen_max, rel=1e-12
    )
    assert datos["gas_transitorio"]["error_rel_balance_masa_max"] == pytest.approx(
        gas.error_rel_balance_max, rel=1e-12
    )
    assert datos["gas_estacionario"]["error_rel_estacionario_garganta"] == pytest.approx(
        est.error_rel_estacionario_garganta, rel=1e-12
    )


def test_fragmento_nucleo_tecnico_real_y_ancho() -> None:
    """Verifica que el fragmento de código en pantalla es real y ≤ 45 caracteres.

    Qué hace:
        Comprueba longitud máxima de línea (`<= 45`) y presencia literal en
        `src/ecuacion_continuidad/continuidad.py`.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Filtra las líneas de código dentro de `continuidad.py` eliminando la
        definición de la constante `LINEAS_NUCLEO_TECNICO` para garantizar que
        aparecen en las funciones ejecutables reales.
    """
    assert 1 <= len(LINEAS_NUCLEO_TECNICO) <= 6
    ruta_src = RAIZ_PROYECTO / "src" / "ecuacion_continuidad" / "continuidad.py"
    cuerpo = ruta_src.read_text(encoding="utf-8").split("def radio_tubo", 1)[1]
    for linea in LINEAS_NUCLEO_TECNICO:
        assert len(linea) <= 45, f"Línea demasiado larga ({len(linea)}): {linea}"
        assert linea in cuerpo, f"Línea ausente del código ejecutable: {linea}"


def test_formato_coma_decimal() -> None:
    """Valida el formato decimal español con coma y notación científica limpia.

    Qué hace:
        Prueba `formatear_coma` y `formatear_cientifico_coma` en casos típicos.

    Parámetros:
        Ninguno.

    Devuelve:
        Ninguno (aserciones pytest).

    Lo no obvio:
        Verifica que `-1e-9` redondeado a 2 decimales no produzca `-0,00`.
    """
    assert formatear_coma(0.20, 2) == "0,20"
    assert formatear_coma(2.0, 2) == "2,00"
    assert formatear_coma(-1e-9, 2) == "0,00"
    assert formatear_cientifico_coma(2.0e-14, 1) == "2,0 × 10⁻¹⁴"
