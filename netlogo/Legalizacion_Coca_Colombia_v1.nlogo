;; =====================================================================
;; MODELO HÍBRIDO DE LEGALIZACIÓN DE LA COCA EN COLOMBIA
;; Versión v1: v0 con las correcciones de cableado acordadas en
;; docs/CONTRATO_INTERFAZ.md (sección 4). No cambia las ecuaciones
;; económicas; los cambios estructurales quedan para v2 en Python.
;; Práctica Empresarial II - Universidad Manuela Beltrán - 2026
;;
;; Los cambios de v0 siguen marcados con [Cxx]. Los de v1 se marcan con
;; [V1-ERR-xx] (ficha de docs/ERRATA_tesis.md) y se describen en
;; REGISTRO_DE_CAMBIOS.md. El territorio de los indicadores son los
;; parches de Colombia (`territorio`, D-02).
;; Guardar este archivo solo con NetLogo 6.4.0 (D-04).
;; =====================================================================

extensions [gis csv table profiler rnd matrix]   ;; [C06] se quitó la extensión sound

; ---------- VARIABLES GLOBALES ----------
; Variables definidas en la interfaz (no se declaran aquí):
;   escenario, num-campesinos, num-policias, num-armados, prob_eradication,
;   cumplimiento, legitimidad, vision, inicio_legalizacion, objetivo_coca,
;   simulation_horizon_ticks, semilla [C03], exportar_imagenes? [C11]
globals [
  total_coca_area
  total_coop_area
  porcentaje_coop
  riqueza_promedio
  legitimidad_promedio
  tick_counter
  erradicaciones_tick
  subsidios_tick
  subsidy_ATI
  subsidy_SA
  subsidy_PPCC
  total_coca_legal_area
  total_coca_ilicita_area
  transiciones_acumuladas
  pago_subsidios_atrasados
  legalizacion
  grievance_promedio
  impuesto_legal
  colombia-map
  data-table
  scale_factor
  costo_procesamiento
  price_cocaine_hcl
  effective_vision
  coaliciones
  tamano_coalicion_promedio
  violencia_sd
  num-armados-activos
  dept_violencia_mult
  weights-cacao weights-coca
  transiciones_tick
  dept_coca_mult
  price_coca_leaf
  price_coca_paste
  price_cacao
  tasa_crecimiento
  umbral_rebelion
  periodo_PDCA
  umbral_movimiento
  subsidy_AAI
  subsidy_PPC
  subsidy_PPCL
  csv-file
  gis_ok            ;; [C04] verdadero si el shapefile cargó correctamente
  territorio        ;; [V1-ERR-01] parches de Colombia (departamento != "")
  cumplimiento_actual         ;; [V1-ERR-11] copia de trabajo del deslizador cumplimiento
  violencia_promedio          ;; [V1-ERR-01] D-02: promedio solo sobre el territorio
  presencia_ilicita_promedio  ;; [V1-ERR-01] D-02: promedio solo sobre el territorio
]

; ---------- BREEDS ----------
breed [campesinos campesino]
breed [policias policia]
breed [armados armado]

; ---------- PROPIEDADES ----------
campesinos-own [
  estado
  riqueza
  aversion_riesgo
  confianza
  vecinos
  grievance
  net_risk
  ingreso_legal
  ingreso_ilicito
  subsidios
  pago
  q-cacao q-coca alpha gamma
  coalicion_id
  state-features
  estado_anterior
]

patches-own [
  stock_coca
  stock_cacao
  capacidad
  presencia_ilicita
  economia_alternativa
  legalizado
  departamento
  violencia_level
]

; =====================================================
; ============= SETUP & CONFIGURACIÓN =============
; =====================================================
to setup
  clear-all
  set violencia_sd 0.25
  set dept_violencia_mult table:make
  table:put dept_violencia_mult "Nariño" 1.8
  table:put dept_violencia_mult "Cauca" 1.6
  table:put dept_violencia_mult "Putumayo" 1.5
  table:put dept_violencia_mult "Norte de Santander" 1.4
  table:put dept_violencia_mult "Antioquia" 1.2
  table:put dept_violencia_mult "Colombia" 1.0
  set dept_coca_mult table:make
  table:put dept_coca_mult "Nariño" 0.84 ; 28% * 3
  table:put dept_coca_mult "Cauca" 0.48 ; 16% * 3
  table:put dept_coca_mult "Putumayo" 0.45 ; 15% * 3
  table:put dept_coca_mult "Norte de Santander" 0.42 ; 14% * 3
  table:put dept_coca_mult "Antioquia" 0.24 ; 8% * 3
  table:put dept_coca_mult "Colombia" 0.1 ; Para otros
  random-seed semilla   ;; [C03] antes: random-seed 42 (todas las corridas eran idénticas)
  set scale_factor 100
  ;; [V1-ERR-11] eliminado: set legitimidad 0.30 (pisaba el deslizador)
  set price_coca_leaf 2164
  set price_coca_paste 2164216
  set price_cacao 2450
  set price_cocaine_hcl 80000000
  ;; [V1-ERR-11] eliminados: set prob_eradication 0.08, set cumplimiento 0.85,
  ;; set objetivo_coca 253, set vision 3, set inicio_legalizacion 24 y
  ;; set simulation_horizon_ticks 120 (pisaban los deslizadores)
  set tasa_crecimiento 0.09
  set umbral_rebelion 0.10
  ;; [V1-ERR-11] activar-legalizacion cambia cumplimiento_actual, no el deslizador,
  ;; para que el valor no pase a la siguiente corrida de BehaviorSpace
  set cumplimiento_actual cumplimiento
  set periodo_PDCA 20
  set pago_subsidios_atrasados false
  set legalizacion false
  set umbral_movimiento 0.40
  set effective_vision vision
  set impuesto_legal 0.15
  ;; [C02] eliminado: set escenario "base"  (anulaba el selector de escenario)
  set subsidy_AAI 1000
  set subsidy_ATI 800
  set subsidy_SA 500
  set subsidy_PPCC 2000
  set subsidy_PPCL 3000
  set erradicaciones_tick 0
  set subsidios_tick 0
  set total_coca_area 0
  set total_coop_area 0
  set total_coca_legal_area 0
  set porcentaje_coop 0
  set riqueza_promedio 0
  set legitimidad_promedio legitimidad
  set tick_counter 0
  set costo_procesamiento 500000
  set coaliciones []
  set weights-cacao matrix:make-constant 1 3 0.1
  set weights-coca matrix:make-constant 1 3 0.1
  set transiciones_tick 0
  setup-gis
  set territorio patches with [departamento != ""]   ;; [V1-ERR-01] 636 parches con el shapefile real
  setup-world
  setup-patches
  setup-agentes
  set data-table table:make
  set total_coca_ilicita_area 0
  set total_coca_legal_area 0
  set grievance_promedio 0
  set transiciones_acumuladas 0
  set num-armados-activos count armados
  reset-ticks
  actualizar-indicadores   ;; [V1-ERR-04] el tick 0 registra el estado inicial real (contrato, sección 1)
  ; ===== MANEJO DEL ARCHIVO CSV =====
  file-close-all ;; Cierra cualquier archivo abierto de corridas anteriores
  set csv-file (word escenario "_" behaviorspace-run-number "_data.csv")
  ;; Si ya existe un archivo con ese nombre, lo borramos
  if file-exists? csv-file [
    carefully [ file-delete csv-file ] [
      print (word "No se pudo borrar el archivo viejo: " csv-file)   ;; [C05]
    ]
  ]
  ;; Creamos el nuevo archivo y escribimos el encabezado
  carefully [
    file-open csv-file
    ;; [V1-ERR-04] esquema de 17 columnas del contrato de interfaz
    file-print "version_modelo,escenario,run_id,semilla,tick,coca_ilicita,coca_legal,coca_total,porc_coop,legitimidad_prom,grievance_prom,armados_activos,riqueza_prom,transiciones_acum,violencia_prom,presencia_ilicita_prom,tamano_coalicion_prom"
    append-csv
  ] [
    print (word "ERROR: No se pudo crear el archivo CSV. " error-message)   ;; [C05]
  ]
end

to setup-gis
  set gis_ok false   ;; [C04]
  carefully [
    set colombia-map gis:load-dataset "gadm41_COL_1.shp"
    gis:set-world-envelope (gis:envelope-of colombia-map)
    show gis:envelope-of colombia-map
    gis:apply-coverage colombia-map "NAME_1" departamento
    ;; [V1-ERR-01] fuera de Colombia apply-coverage deja NaN (número), no "" (E16)
    ask patches [ if not is-string? departamento [ set departamento "" ] ]
    if count patches with [departamento != ""] = 0 [
      print "Coverage falló - chequea field NAME_1"   ;; [C05]
    ]
    set gis_ok true   ;; [C04]
  ] [
    print "GIS falló: usando fallback rectangular - la simulación continúa"   ;; [C05]
    resize-world -20 20 -20 20
    ask patches [
      set departamento "Colombia"
      set legalizado false
    ]
  ]
end

to setup-world
  ask patches [ set pcolor black ]
  if gis_ok [   ;; [C04] solo se dibuja el mapa si el shapefile cargó
    gis:set-drawing-color gray
    gis:fill colombia-map 1
    gis:set-drawing-color white
    gis:draw colombia-map 1
  ]
  ask patches with [departamento != ""] [
    set pcolor scale-color red stock_coca 0 1
    if (departamento = "Nariño" or departamento = "Cauca") and stock_coca > 0.5 [ set pcolor [150 0 0] ]
  ]
end

to setup-patches
  if gis_ok [   ;; [C04]
    gis:set-drawing-color gray
    gis:fill colombia-map 1
    gis:set-drawing-color white
    gis:draw colombia-map 1
  ]
  ask patches [
    set stock_coca random-float 0.5
    set stock_cacao random-float 0.5
    set capacidad 100 + random 50
    set presencia_ilicita random-float 0.5
    set economia_alternativa random-float 1.0
    set legalizado false
    ;; [V1-ERR-01] eliminado: set departamento "" (borraba el departamento asignado por el GIS, E01)
    set violencia_level random-normal 0.3 violencia_sd
    if departamento != "" [
      let mult table:get-or-default dept_violencia_mult departamento 1.0
      set violencia_level violencia_level * mult
      set violencia_level min list 1 max list 0 violencia_level
      if violencia_level > 0.5 [ set stock_coca stock_coca + 0.1 ]
      set presencia_ilicita random-float 0.5
      if departamento = "Nariño" [ set stock_coca stock_coca + random-float 1.0 * 0.9 ]
      if departamento = "Cauca" [ set stock_coca stock_coca + random-float 1.0 * 0.8 ]
      if departamento = "Putumayo" [ set stock_coca stock_coca + random-float 1.0 * 0.7 ]
      if departamento = "Norte de Santander" [ set stock_coca stock_coca + random-float 1.0 * 0.6 ]
      if departamento = "Antioquia" [ set stock_coca stock_coca + random-float 1.0 * 0.5 ]
      set capacidad 100 + (stock_coca * 100)
    ]
    set pcolor scale-color blue stock_coca 0 1
    if (departamento = "Nariño" or departamento = "Cauca") and stock_coca > 0.5 [ set pcolor [150 0 0] ]
  ]
end

to setup-agentes
  create-campesinos num-campesinos [
    let target-camp one-of patches with [departamento != ""]
    set coalicion_id 0
    ifelse target-camp != nobody [ move-to target-camp ] [ setxy random-xcor random-ycor ]
    set color green
    set size 1
    set riqueza random-float 1 * scale_factor
    set aversion_riesgo random-float 1
    set confianza legitimidad
    set estado "cacao"
    set estado_anterior "cacao"
    set pago 0
    set vecinos campesinos in-radius effective_vision
    set q-cacao 0
    set q-coca 0
    set alpha 0.1
    set gamma 0.9
  ]
  create-policias num-policias [
    let target-pol one-of patches with [departamento != ""]
    ifelse target-pol != nobody [ move-to target-pol ] [ setxy random-xcor random-ycor ]
    set color blue
    set size 1.5
  ]
  create-armados num-armados [
    let target-arm one-of patches with [departamento != ""]
    ifelse target-arm != nobody [ move-to target-arm ] [ setxy random-xcor random-ycor ]
    set color black
    set size 1.5
  ]
end

; =====================================================
; ================ CICLO PRINCIPAL ================
; =====================================================
to go
  ;; [C08] eliminado profiler:start (generaba salida en consola cada 10 ticks)
  ask patches [
    set violencia_level min list 1 max list 0 (violencia_level * 0.95 + random-normal 0 violencia_sd / 5)
  ]
  if ticks >= simulation_horizon_ticks [
    if exportar_imagenes? [ export-graphics ]   ;; [C11]
    file-close-all
    stop
  ]
  if ticks = inicio_legalizacion and escenario != "base" [
    activar-legalizacion
  ]
  ;; [V1-ERR-02] pago de los subsidios atrasados en total-realista (antes estaba dentro de
  ;; activar-legalizacion, que solo corre en el tick 24, E04). Los pagos retroactivos van en v2.
  if escenario = "total-realista" and ticks = 100 [
    set cumplimiento_actual 1.0
    set pago_subsidios_atrasados true
  ]
  ask patches [
    set stock_coca stock_coca + tasa_crecimiento * stock_coca * (1 - stock_coca / capacidad)
    set stock_cacao stock_cacao + tasa_crecimiento * stock_cacao * (1 - stock_cacao / capacidad)
    if stock_coca > capacidad [ set stock_coca capacidad ]
    if stock_cacao > capacidad [ set stock_cacao capacidad ]
    ;; [V1-ERR-05] eliminados dos decaimientos extra de violencia (x 0.95 dos veces, E07)
  ]
  set transiciones_tick 0
  ask campesinos [
    ;; [V1-ERR-06] eliminado el conteo de transiciones aquí: se cuenta en decidir-cultivo y
    ;; se acumula una sola vez por tick después del bucle (E08)
    calcular-grievance
    calcular-riesgo
    decidir-cultivo
    jugar-dilema
    cosechar-y-mover
  ]
  set transiciones_acumuladas transiciones_acumuladas + transiciones_tick   ;; [V1-ERR-06]
  ask armados [
    rt random 360
    fd 1
    if [departamento] of patch-here = "" [ back 1 ]
    ask patches in-radius 2 [
      let mult table:get-or-default dept_violencia_mult departamento 1.0
      set presencia_ilicita presencia_ilicita + 0.05
      if presencia_ilicita > 1 [ set presencia_ilicita 1 ]
      set violencia_level min list 1 (violencia_level + 0.1 * mult + random-normal 0 violencia_sd)
      if violencia_level > 1 [ set violencia_level 1 ]
    ]
  ]
  ;; [V1-ERR-05] eliminada la segunda ronda de campesinos (las decisiones corrían dos veces por tick, E07)
  ask armados [
    set presencia_ilicita min list 1 (presencia_ilicita + 0.05)
    set violencia_level min list 1 (violencia_level + 0.1)
  ]
  ask campesinos [
    if [violencia_level] of patch-here > 0.7 and random-float 1 < 0.05 [
      set riqueza max list 0 (riqueza - (riqueza * 0.1))   ;; [V1-ERR-13] antes x scale_factor: anulaba la riqueza (E09)
      set grievance grievance + 0.05
    ]
  ]
  erradicacion-y-subsidios
  actualizar-indicadores
  actualizar-colores
  ;; [V1-ERR-04] eliminado: set total_coca_area sum [stock_coca] of patches (E19)
  ;; [C08] eliminado profiler:stop y show profiler:report
  desmovilizacion-armados
  tick
  append-csv   ;; [V1-ERR-04] después de tick, con el mismo tick que registra BehaviorSpace
  if ticks >= simulation_horizon_ticks [ file-close-all ]
end

to desmovilizacion-armados
  if legalizacion [
    ;; [C10] se calcula una sola vez por tick (antes se recalculaba para cada armado; el resultado es el mismo)
    let coca_ilicita_actual count territorio with [stock_coca > 0.7 and not legalizado]   ;; [V1-ERR-01]
    let coca_ilicita_max 300   ;; [V1-ERR-12] se conserva en v1; se recalibra en v2
    ask armados [
      let prob_morir 0.002 + (0.018 * (1 - coca_ilicita_actual / coca_ilicita_max))
      ;; [C09] si no hay campesinos en el radio se usa la legitimidad inicial (antes: error por promedio de lista vacía)
      let cercanos campesinos in-radius 5
      let legitimidad_local ifelse-value (any? cercanos) [ mean [confianza] of cercanos ] [ legitimidad ]
      set prob_morir prob_morir + (0.01 * (1 - legitimidad_local))
      set prob_morir max list 0 (min list 1 prob_morir)   ;; [V1-ERR-12] acotada a [0, 1] (E20)
      if random-float 1.0 < prob_morir [
        set color grey
        ;; [C07] eliminado: wait 0.3 (pausaba toda la simulación)
        set breed policias
        set color blue
        set size 1.8
      ]
    ]
  ]
  set num-armados-activos count armados ; actualizar contador
end

;; [V1-ERR-04] una fila por tick con las 17 columnas del contrato (incluye el tick 0)
to append-csv
  file-print (word
    "v1," escenario "," behaviorspace-run-number "," semilla "," ticks ","
    total_coca_ilicita_area "," total_coca_legal_area "," total_coca_area ","
    porcentaje_coop "," legitimidad_promedio "," grievance_promedio ","
    num-armados-activos "," riqueza_promedio "," transiciones_acumuladas ","
    violencia_promedio "," presencia_ilicita_promedio "," tamano_coalicion_promedio
  )
end

; =====================================================
; ============= PROCEDIMIENTOS CLAVE ==============
; =====================================================
to formar-coaliciones
  set coaliciones []
  ask campesinos with [confianza > 0.5] [
    let potenciales vecinos with [confianza > 0.5 and coalicion_id = 0]
    if count potenciales >= 2 [
      let nueva_coalicion (turtle-set self potenciales)
      let id_coal length coaliciones + 1
      ask nueva_coalicion [ set coalicion_id id_coal ]
      set coaliciones lput nueva_coalicion coaliciones
    ]
  ]
  if length coaliciones > 0 [
    set tamano_coalicion_promedio mean (map [c -> count c] coaliciones)
  ]
  set tamano_coalicion_promedio 0
end

to activar-legalizacion
  set legalizacion true
  ifelse escenario = "parcial" [
    ask patches with [departamento = "Nariño" or departamento = "Cauca"] [ set legalizado true ]
  ][
    ask territorio [ set legalizado true ]   ;; [V1-ERR-01] antes: ask patches (incluía los de fuera de Colombia)
  ]
  ;; [V1-ERR-02] total-realista ya no sube a 1.0 aquí: conserva cumplimiento hasta el tick 100 (ver go)
  ;; [V1-ERR-11] se cambia cumplimiento_actual, no el deslizador
  if escenario = "total-buena" [ set cumplimiento_actual 1.0 ]
  if escenario = "total-mala" [ set cumplimiento_actual 0.60 ]
end

to calcular-grievance
  let ingreso_coca ([stock_coca] of patch-here) * price_coca_leaf / capacidad
  let ingreso_pasta ([stock_coca] of patch-here) * 10.3 * price_coca_paste / max list 1 capacidad - (costo_procesamiento * stock_coca)
  let ingreso_hcl ifelse-value (random-float 1 < 0.1) [
    (([stock_coca] of patch-here) * 1.03 * price_cocaine_hcl / max list 1 capacidad) - (costo_procesamiento * 2)
  ] [ 0 ]
  set ingreso_ilicito ifelse-value (random-float 1 < 0.35) [ ingreso_pasta + ingreso_hcl ] [ ingreso_coca ]
  set ingreso_legal ([stock_cacao] of patch-here) * price_cacao / max list 1 capacidad
  set subsidios (subsidy_AAI + subsidy_ATI + subsidy_SA + subsidy_PPCC + subsidy_PPCL) * cumplimiento_actual * scale_factor   ;; [V1-ERR-11]
  if ([legalizado] of patch-here) and (estado = "coca_legal") [
    set ingreso_legal ingreso_legal + ingreso_ilicito * (1 - impuesto_legal)
    set ingreso_ilicito 0
  ]
  set grievance (((ingreso_ilicito - (ingreso_legal + subsidios)) / (ingreso_ilicito + 1)) * (1 - confianza))
end

to calcular-riesgo
  let riesgo_arresto ifelse-value (legalizacion and ([legalizado] of patch-here))
    [0]
    [prob_eradication * (1 - [presencia_ilicita] of patch-here) + [violencia_level] of patch-here * 0.2]
  set net_risk (aversion_riesgo * riesgo_arresto)
end

to jugar-dilema
  set pago 0 * scale_factor
  set vecinos campesinos in-radius effective_vision
  let num_C count vecinos with [estado = "cacao" or estado = "coca_legal"]
  let num_D count vecinos with [estado = "coca_ilicita"]
  let action_mia ifelse-value (estado = "cacao" or estado = "coca_legal") ["C"] ["D"]
  ifelse coalicion_id > 0 [
    let mi_coalicion item (coalicion_id - 1) coaliciones
    let beneficio_total (sum [ingreso_legal + subsidios] of mi_coalicion with [action_mia = "C"] * scale_factor) +
      (sum [ingreso_ilicito] of mi_coalicion with [action_mia = "D"] * scale_factor * 0.5)
    let contribucion ifelse-value (action_mia = "C") [ingreso_legal + subsidios] [ingreso_ilicito]
    set pago (beneficio_total / count mi_coalicion) * (contribucion / sum [contribucion] of mi_coalicion)
    let pago_individual num_C * (ingreso_legal + subsidios) * scale_factor + num_D * ingreso_ilicito * 0.5 * scale_factor
    if pago < pago_individual * 0.9 [
      ask mi_coalicion [ set coalicion_id 0 ]
      set pago pago_individual
    ]
  ] [
    ifelse action_mia = "C" [
      set pago num_C * (ingreso_legal + subsidios) * scale_factor + num_D * 0
    ] [
      set pago num_C * ingreso_ilicito * scale_factor + num_D * (ingreso_ilicito * 0.5) * scale_factor
    ]
  ]
  let mejor one-of vecinos with-max [riqueza]
  if mejor != nobody and random-float 1 < 0.25 [
    set aversion_riesgo [aversion_riesgo] of mejor
  ]
end

to cosechar-y-mover
  set riqueza riqueza + pago
  let recompensa pago - net_risk
  let max-q-future max (list q-cacao q-coca)
  ifelse estado = "cacao" [
    set q-cacao q-cacao + alpha * (recompensa + gamma * max-q-future - q-cacao)
  ] [
    set q-coca q-coca + alpha * (recompensa + gamma * max-q-future - q-coca)
  ]
  if random-float 1 < umbral_movimiento [
    let destino one-of patches with [departamento != "" and pcolor != black]
    if destino != nobody [
      move-to destino
    ]
  ]
  set size 1
  set vecinos campesinos in-radius effective_vision
end

to erradicacion-y-subsidios
  set erradicaciones_tick 0
  set subsidios_tick 0
  ask policias [
    ;; [V1-ERR-14] cada policía erradica con probabilidad prob_eradication (antes no se usaba, E12)
    let target ifelse-value (random-float 1 < prob_eradication)
      [ one-of campesinos in-radius 2 with [estado = "coca_ilicita"] ] [ nobody ]
    if target != nobody [
      ask target [
        set estado "cacao"
        set color green
        ;; [C06] eliminado: sonido WOODBLOCK
      ]
      set erradicaciones_tick erradicaciones_tick + 1
      ;; [C06] eliminado: sonido ACOUSTIC GRAND PIANO
    ]
  ]
  set subsidios_tick sum [subsidios] of (campesinos with [estado = "cacao" or estado = "coca_legal"])
end

to actualizar-indicadores
  set grievance_promedio mean [grievance] of campesinos
  ;; [V1-ERR-01] áreas y promedios sobre el territorio (D-02). [V1-ERR-04] total = ilícita + legal
  set total_coca_ilicita_area count territorio with [stock_coca > 0.7 and not legalizado]
  set total_coca_legal_area count territorio with [legalizado = true and stock_coca > 0.7]
  set total_coca_area total_coca_ilicita_area + total_coca_legal_area
  set violencia_promedio mean [violencia_level] of territorio
  set presencia_ilicita_promedio mean [presencia_ilicita] of territorio
  set total_coop_area count campesinos with [estado = "cacao" or estado = "coca_legal"]
  set porcentaje_coop (total_coop_area / count campesinos) * 100
  set riqueza_promedio mean [riqueza] of campesinos / scale_factor
  set legitimidad_promedio mean [confianza] of campesinos
  set tick_counter ticks
end

to evaluar-politica
  if total_coca_area > objetivo_coca [
    set prob_eradication prob_eradication * 1.1
  ]
  if porcentaje_coop > 70 [
    set legitimidad min list 1 (legitimidad + 0.05)
  ]
end

to actualizar-colores
  ask patches with [departamento != ""] [
    ifelse legalizado and stock_coca > 0.5 [
      set pcolor scale-color green stock_coca 0 1
    ] [
      set pcolor scale-color red stock_coca 0 1
    ]
    if (departamento = "Nariño" or departamento = "Cauca") and stock_coca > 0.5 [ set pcolor [150 0 0] ]
  ]
end

to decidir-cultivo
  set estado_anterior estado   ;; [V1-ERR-06] antes nunca se actualizaba (E17)
  calcular-grievance
  calcular-riesgo
  let num_vecinos count vecinos
  let normalized_vecinos num_vecinos / 20
  set state-features (list grievance net_risk normalized_vecinos)
  let features-matrix matrix:from-column-list (list state-features)
  let q-cacao-matrix matrix:times weights-cacao features-matrix
  let q-cacao-approx matrix:get q-cacao-matrix 0 0
  let q-coca-matrix matrix:times weights-coca features-matrix
  let q-coca-approx matrix:get q-coca-matrix 0 0
  set estado ifelse-value (q-cacao-approx > q-coca-approx) ["cacao"] ["coca_ilicita"]
  if legalizacion and [legalizado] of patch-here [ set estado "coca_legal" set color yellow ]
  if estado != estado_anterior and (estado = "coca_legal" or estado = "cacao") and estado_anterior = "coca_ilicita" [
    set transiciones_tick transiciones_tick + 1
    ; Visual: Parpadeo temporal (cambio tamaño) y color
    set size 2 ; Agrandar temporalmente
    set color ifelse-value (estado = "coca_legal") [yellow] [green]
    ;; [C06] eliminado: sonido TUBULAR BELLS (campana ascendente)
    ; Reset tamaño en próximo tick (en cosechar-y-mover)
  ]
  if estado = "coca_ilicita" [ set color red ]
  let reward pago / scale_factor
  let err reward - ifelse-value (estado = "cacao") [q-cacao-approx] [q-coca-approx]
  let update-vector map [f -> alpha * err * f] state-features
  let update-matrix matrix:from-row-list (list update-vector)
  ifelse estado = "cacao" [
    set weights-cacao matrix:plus weights-cacao update-matrix
  ] [
    set weights-coca matrix:plus weights-coca update-matrix
  ]
  set weights-cacao matrix:map [v -> max list (min list v 100) -100] weights-cacao
  set weights-coca matrix:map [v -> max list (min list v 100) -100] weights-coca
end

to export-csv
  if file-exists? "resultados.csv" [
    carefully [ file-close ] [ ] ; cierra sin quejarse si ya está cerrado
    file-delete "resultados.csv" ; ahora sí se puede borrar
  ]
  file-open "resultados.csv"
  if ticks = 0 [
    file-print "ticks,escenario,coca_ilicita_ha,coca_legal_ha,porcentaje_coop,legitimidad,riqueza_prom,grievance,armados_activos,transiciones"
  ]
  file-print (word
    ticks ","
    escenario ","
    total_coca_ilicita_area ","
    total_coca_legal_area ","
    precision porcentaje_coop 2 ","
    precision legitimidad_promedio 3 ","
    precision riqueza_promedio 0 ","
    precision grievance_promedio 3 ","
    num-armados-activos ","
    transiciones_acumuladas
  )
  file-close
  print "Datos guardados en resultados.csv"
end

to export-reporte
  let file "reporte_escenario.csv"
  if file-exists? file [ file-delete file ]
  file-open file
  file-print "tick,coca_area,porc_coop,riqueza,legitimidad,erradicaciones"
  repeat simulation_horizon_ticks [
    file-print (word ticks "," total_coca_area "," porcentaje_coop "," riqueza_promedio "," legitimidad_promedio "," erradicaciones_tick)
  ]
  file-close
  user-message "Reporte generado: reporte_escenario.csv"
end

to export-visual
  export-view (word "mapa_" ticks ".png")
  export-plot "Coca Area Over Time" (word "plot_" ticks ".png")
end

to analizar-sensibilidad [num_runs]
  let resultados []
  let params (list "cumplimiento" "prob_eradication" "tasa_crecimiento" "violencia_sd")
  repeat num_runs [
    random-seed new-seed
    foreach params [ p ->
      let old_val run-result p
      run (word "set " p " " old_val " + random-float 0.4 - 0.2")
    ]
    setup
    repeat simulation_horizon_ticks [ go ]
    let metrics (list total_coca_area porcentaje_coop riqueza_promedio legitimidad_promedio tamano_coalicion_promedio)
    set resultados lput metrics resultados
  ]
  let transposed []
  let num_cols length (item 0 resultados)
  foreach (range num_cols) [ i ->
    let col map [r -> item i r] resultados
    set transposed lput col transposed
  ]
  let medias map mean transposed
  let sds map standard-deviation transposed
  let ci95 map [sd -> 1.96 * sd / sqrt num_runs] sds
end

to export-graphics
  ;; [C11] eliminado clear-all-plots: borraba las gráficas justo antes de exportarlas
  let base-name (word escenario "_")
  export-view (word base-name "mapa.png")
  export-plot "Dinámica de áreas" (word base-name "areas.png")
  export-plot "Riqueza y legitimidad" (word base-name "riqueza_legitimidad.png")
  export-plot "Coca Area Over Time" (word base-name "coca_tiempo.png")
  export-plot "Desmovilización de grupos armados" (word base-name "desmovilizacion.png")
  print (word "Imágenes guardadas: " base-name "*.png")
end

;; ==============================================================
;; BOTÓN: GUARDAR TODO AHORA (CSV + IMÁGENES) - FUNCIONA EN CUALQUIER TICK
;; ==============================================================
to guardar-todo-ahora
  actualizar-indicadores
  append-csv
  ;; [C11] eliminado clear-all-plots
  export-graphics
  user-message (word
    "¡TODO GUARDADO CORRECTAMENTE!\n\n"
    "Escenario: " escenario "\n"
    "Tick: " ticks "\n"
    "Archivos creados:\n"
    "→ " csv-file "\n"
    "→ " escenario "_mapa.png (y otros 4 gráficos)\n\n"
    "¡Listo para tu tesis!"
  )
end
@#$#@#$#@
GRAPHICS-WINDOW
215
10
667
462
-1
-1
9.0
1
10
1
1
1
0
1
1
1
-25
24
-25
24
0
0
1
ticks
30.0

BUTTON
5
10
70
43
NIL
setup
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
75
10
140
43
NIL
go
T
1
T
OBSERVER
NIL
NIL
NIL
NIL
0

BUTTON
145
10
205
43
go 1
go
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
0

PLOT
5
50
205
215
Dinámica de áreas
ticks
valor
0.0
120.0
0.0
10.0
true
true
"" ""
PENS
"Coca Ilícita" 1.0 0 -2674135 true "" "plot total_coca_ilicita_area"
"Coca Legal" 1.0 0 -10899396 true "" "plot total_coca_legal_area"
"% Coop" 1.0 0 -13345367 true "" "plot porcentaje_coop"
"Transiciones" 1.0 0 -1184463 true "" "plot transiciones_tick"

PLOT
5
220
205
385
Riqueza y legitimidad
ticks
valor
0.0
120.0
0.0
1.0
true
true
"" ""
PENS
"Riqueza prom." 1.0 0 -955883 true "" "plot riqueza_promedio"
"Legitimidad" 1.0 0 -13345367 true "" "plot legitimidad_promedio"
"Grievance Promedio" 1.0 0 -2674135 true "" "plot grievance_promedio"
"% Coop" 1.0 0 -10899396 true "" "plot porcentaje_coop"

PLOT
5
390
205
555
Coca Area Over Time
ticks
área
0.0
120.0
0.0
10.0
true
true
"" ""
PENS
"Total Coca Area" 1.0 0 -16777216 true "" "plot total_coca_area"
"Coca Ilícita" 1.0 0 -2674135 true "" "plot total_coca_ilicita_area"
"Coca Legal" 1.0 0 -10899396 true "" "plot total_coca_legal_area"

PLOT
215
470
667
620
Desmovilización de grupos armados
ticks
armados
0.0
120.0
0.0
550.0
true
true
"" ""
PENS
"Armados" 1.0 0 -16777216 true "" "plot num-armados-activos"

CHOOSER
680
10
880
55
escenario
escenario
"base" "parcial" "total-mala" "total-buena" "total-realista"
0

SLIDER
680
60
880
93
semilla
semilla
0
100000
42.0
1
1
NIL
HORIZONTAL

SLIDER
680
98
880
131
num-campesinos
num-campesinos
0
2000
994.0
1
1
NIL
HORIZONTAL

SLIDER
680
136
880
169
num-policias
num-policias
0
300
69.0
1
1
NIL
HORIZONTAL

SLIDER
680
174
880
207
num-armados
num-armados
0
1000
500.0
1
1
NIL
HORIZONTAL

SLIDER
680
212
880
245
prob_eradication
prob_eradication
0
1
0.08
0.01
1
NIL
HORIZONTAL

SLIDER
680
250
880
283
cumplimiento
cumplimiento
0
1
0.85
0.05
1
NIL
HORIZONTAL

SLIDER
680
288
880
321
legitimidad
legitimidad
0
1
0.3
0.05
1
NIL
HORIZONTAL

SLIDER
680
326
880
359
vision
vision
1
10
3.0
1
1
NIL
HORIZONTAL

SLIDER
680
364
880
397
inicio_legalizacion
inicio_legalizacion
0
120
24.0
1
1
NIL
HORIZONTAL

SLIDER
680
402
880
435
simulation_horizon_ticks
simulation_horizon_ticks
10
500
120.0
10
1
NIL
HORIZONTAL

SLIDER
680
440
880
473
objetivo_coca
objetivo_coca
0
3000
253.0
1
1
NIL
HORIZONTAL

SWITCH
680
478
880
511
exportar_imagenes?
exportar_imagenes?
0
1
-1000

MONITOR
890
10
1060
55
Coca Ilícita (parcelas)
total_coca_ilicita_area
0
1
11

MONITOR
890
60
1060
105
Coca Legal (parcelas)
total_coca_legal_area
0
1
11

MONITOR
890
110
1060
155
% Cooperación
porcentaje_coop
1
1
11

MONITOR
890
160
1060
205
Legitimidad prom.
legitimidad_promedio
3
1
11

MONITOR
890
210
1060
255
Grievance prom.
grievance_promedio
3
1
11

MONITOR
890
260
1060
305
Grupos armados activos
num-armados-activos
0
1
11

MONITOR
890
310
1060
355
Riqueza prom.
riqueza_promedio
1
1
11

MONITOR
890
360
1060
405
Transiciones acum.
transiciones_acumuladas
0
1
11

MONITOR
890
410
1060
455
Erradicaciones (tick)
erradicaciones_tick
0
1
11

MONITOR
890
460
1060
505
Policías
count policias
0
1
11

BUTTON
890
510
1060
543
EXPORT CSV
export-csv
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
890
548
1060
581
Export Visual
export-visual
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
890
586
1060
619
GUARDAR TODO AHORA
guardar-todo-ahora
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1
@#$#@#$#@
## QUÉ ES

Modelo híbrido de simulación basada en agentes sobre la legalización regulada de la coca en Colombia. Versión **v0 reconstruida** a partir del código entregado en el documento "Código Modelo Hibrido Final.docx".

Conserva la lógica original y solo incluye los cambios mínimos para que compile, ejecute los cinco escenarios y sea reproducible. Los cambios están marcados en el código como [Cxx] y descritos en REGISTRO_DE_CAMBIOS.md.

## CÓMO USARLO

1. Copie en la carpeta del modelo los archivos gadm41_COL_1.shp, .shx, .dbf, .prj y .cpg (GADM 4.1, Colombia, nivel 1, descarga gratuita en gadm.org).
2. Elija el escenario y la semilla, pulse setup y luego go.
3. Si el shapefile no carga, el modelo usa automáticamente un mundo rectangular de respaldo.

## CORRIDAS DE REFERENCIA

Herramientas > BehaviorSpace > experimento "referencia_5x30": 5 escenarios x 30 semillas, 120 ticks, indicadores en cada tick.

## ERRORES CONOCIDOS

Los errores de lógica del modelo original se conservan a propósito en esta versión (ver sección "Errores pendientes" del registro). Se corrigen en la versión mejorada en Python.
@#$#@#$#@
default
true
0
Polygon -7500403 true true 150 5 40 250 150 205 260 250
@#$#@#$#@
NetLogo 6.4.0
@#$#@#$#@
setup
repeat 10 [ go ]
@#$#@#$#@
@#$#@#$#@
<experiments>
  <experiment name="referencia_v1_5x50" repetitions="1" sequentialRunOrder="true" runMetricsEveryStep="true">
    <setup>setup</setup>
    <go>go</go>
    <timeLimit steps="120"/>
    <metric>total_coca_ilicita_area</metric>
    <metric>total_coca_legal_area</metric>
    <metric>total_coca_area</metric>
    <metric>porcentaje_coop</metric>
    <metric>legitimidad_promedio</metric>
    <metric>grievance_promedio</metric>
    <metric>num-armados-activos</metric>
    <metric>riqueza_promedio</metric>
    <metric>transiciones_acumuladas</metric>
    <metric>erradicaciones_tick</metric>
    <metric>violencia_promedio</metric>
    <metric>presencia_ilicita_promedio</metric>
    <metric>tamano_coalicion_promedio</metric>
    <enumeratedValueSet variable="escenario">
      <value value="&quot;base&quot;"/>
      <value value="&quot;parcial&quot;"/>
      <value value="&quot;total-mala&quot;"/>
      <value value="&quot;total-buena&quot;"/>
      <value value="&quot;total-realista&quot;"/>
    </enumeratedValueSet>
    <steppedValueSet variable="semilla" first="1000" step="1" last="1049"/>
    <enumeratedValueSet variable="cumplimiento">
      <value value="0.85"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="legitimidad">
      <value value="0.3"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="prob_eradication">
      <value value="0.08"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="vision">
      <value value="3"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="inicio_legalizacion">
      <value value="24"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="simulation_horizon_ticks">
      <value value="120"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="objetivo_coca">
      <value value="253"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="exportar_imagenes?">
      <value value="false"/>
    </enumeratedValueSet>
  </experiment>
  <experiment name="prueba_rapida_v1_5x2" repetitions="1" sequentialRunOrder="true" runMetricsEveryStep="true">
    <setup>setup</setup>
    <go>go</go>
    <timeLimit steps="120"/>
    <metric>total_coca_ilicita_area</metric>
    <metric>total_coca_legal_area</metric>
    <metric>total_coca_area</metric>
    <metric>porcentaje_coop</metric>
    <metric>legitimidad_promedio</metric>
    <metric>grievance_promedio</metric>
    <metric>num-armados-activos</metric>
    <metric>riqueza_promedio</metric>
    <metric>transiciones_acumuladas</metric>
    <metric>erradicaciones_tick</metric>
    <metric>violencia_promedio</metric>
    <metric>presencia_ilicita_promedio</metric>
    <metric>tamano_coalicion_promedio</metric>
    <enumeratedValueSet variable="escenario">
      <value value="&quot;base&quot;"/>
      <value value="&quot;parcial&quot;"/>
      <value value="&quot;total-mala&quot;"/>
      <value value="&quot;total-buena&quot;"/>
      <value value="&quot;total-realista&quot;"/>
    </enumeratedValueSet>
    <steppedValueSet variable="semilla" first="1000" step="1" last="1001"/>
    <enumeratedValueSet variable="cumplimiento">
      <value value="0.85"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="legitimidad">
      <value value="0.3"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="prob_eradication">
      <value value="0.08"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="vision">
      <value value="3"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="inicio_legalizacion">
      <value value="24"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="simulation_horizon_ticks">
      <value value="120"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="objetivo_coca">
      <value value="253"/>
    </enumeratedValueSet>
    <enumeratedValueSet variable="exportar_imagenes?">
      <value value="false"/>
    </enumeratedValueSet>
  </experiment>
</experiments>
@#$#@#$#@
@#$#@#$#@
default
0.0
-0.2 0 0.0 1.0
0.0 1 1.0 0.0
0.2 0 0.0 1.0
link direction
true
0
Line -7500403 true 150 150 90 180
Line -7500403 true 150 150 210 180
@#$#@#$#@
0
@#$#@#$#@
