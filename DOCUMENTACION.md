# 📘 Documentación Oficial: Ecosistema Analítico de Cobranza Data-Driven

Este documento sirve como guía técnica y estratégica para comprender, operar y escalar la plataforma de cobranza inteligente desarrollada en Python y Streamlit.

---

## 1. Visión General del Proyecto
El ecosistema es una solución *end-to-end* diseñada para modernizar la gestión de cartera morosa. A través de la combinación de reglas de negocio, segmentación estadística (K-Means) y scoring predictivo (Árboles de Decisión), el sistema clasifica deudores, determina su canal óptimo de contacto y proyecta el retorno sobre la inversión (ROI).

---

## 2. Arquitectura y Generación de Datos (Data Simulator)
Dado que el ecosistema requiere probar lógicas complejas, se construyó un motor de simulación (`DebtDataGenerator`) que crea una cartera realista de miles de clientes distribuidos en 4 tablas relacionales, vinculadas por un `id_cliente`:

1. **Consolidado del Mes:** Contiene el perfil demográfico y crediticio base. Incluye: Monto de la deuda (distribución Lognormal simulando deudas reales en COP), días de mora, marca del producto, ciudad de residencia, estrato socioeconómico y edad.
2. **Portafolio de Mora Diario:** Un *snapshot* diario del saldo pendiente actualizado y el rango de mora (Ej. 1-30 días, 31-60, etc.).
3. **Gestiones e Historial de Compromisos:** Registro de los apuntes realizados por los negociadores. A través del procesamiento de texto, simula si el deudor generó un compromiso de pago (Promesa) y si la cumplió (PDP).
4. **Logs de Comunicación Omnicanal:** Historial de intentos de contacto por WhatsApp, SMS y Teléfono, registrando la hora de contacto y el estado de entrega (Leído, Contestado, No Contestado).

---

## 3. Pipeline de Machine Learning (ML Logic)
El corazón analítico reside en la clase `MLPipeline`, que ejecuta transformaciones en tres fases secuenciales:

### Fase A: Ingesta y Limpieza
- Cruza las 4 tablas en un único *Dataframe* consolidado.
- Calcula el historial previo de promesas: Si un cliente rompió promesas anteriores, esto impactará negativamente su calificación.

### Fase B: Feature Engineering y Modelamiento
- **Ingeniería de Características:** Crea variables como `Recencia_Pago` (Días desde el último pago real), `Intensidad_Contacto` (Intentos en 48h) y un `Sentiment_Score` (Análisis de los comentarios de gestión para deducir riesgo alto o propenso a pagar).
- **Clustering de Perfiles (K-Means):** Utilizando el estrato, la edad, el saldo y la recencia, agrupa a los clientes en 4 perfiles accionables: *Pagadores Crónicos, Jóvenes Alto Riesgo, Deudores Inubicables, y Altos Montos Disputados*.
- **Scoring de Probabilidad (Árbol de Decisión):** Entrena un modelo que asigna a cada deudor una `Probabilidad_Recaudo` (de 0% a 100%).

### Fase C: Motor de Decisión Estratégica
- **Cálculo de Canal Óptimo:** Mide el Hit Rate histórico de un deudor por cada canal. Si un cliente siempre abre WhatsApp pero nunca contesta llamadas, se etiqueta como "Solo Digital".
- **Prime Time:** Calcula la hora de mayor efectividad de contacto general en la operación.

---

## 4. Guía del Tablero de Control (Dashboard)

El tablero (renderizado a través de Streamlit) está diseñado para altos directivos y líderes de estrategia. 

### A. KPIs Operativos y de Negocio
Ubicado en la parte superior, monitorea la salud financiera y operativa de la campaña:
*   **Portafolio Mora:** Valor total de la deuda expuesta en riesgo (en pesos COP).
*   **Recaudo Esperado:** Valor monetario proyectado a recuperar (Monto de Deuda x Probabilidad de Recaudo individual).
*   **CPE (ROI):** *Cost Per Effectiveness*. Compara el recaudo esperado frente a lo que cuesta ejecutar la campaña según la matriz de costos de canal (WhatsApp: $150 COP, Llamada: $2,500 COP, etc.).
*   **Tasa FPD/SPD:** El % de la cartera que son deudores tempranos (First/Second Payment Default).
*   **Cobertura (Contacto):** Porcentaje del portafolio que logramos tocar con efectividad.
*   **Hit Rate (RPC - Right Party Contact):** Porcentaje de las cuentas donde verificamos que hablamos con el deudor.
*   **Conversión Acuerdos:** De los clientes reales con los que hablamos (RPC), cuántos se comprometieron a pagar.
*   **Efectividad (PDP):** De las promesas generadas, cuántas realmente se transformaron en pagos cumplidos (Promise to Pay).

### B. Insights y Recomendaciones Estratégicas
Son tarjetas inteligentes que analizan métricas en tiempo real (como la tasa FPD o el volumen de Acuerdos) para arrojar alertas sobre qué estrategias debes aplicar o modificar en tu operación para mejorar la conversión.

### C. Navegación por Pestañas (Tabs)
1.  **🧩 Visión Global & Demografía:** 
    *   *Scatter Plot (K-Means):* Para entender dónde se concentra la mayor deuda según el clúster. 
    *   *Sunburst:* Mapa jerárquico para ver el peso de cada Marca y Estrato dentro de los perfiles.
2.  **⚡ Desempeño Operativo & Geografía:** 
    *   *Matriz de Calor (Heatmap):* Revela a qué hora y por qué canal debes enviar campañas.
    *   *Mapa/Barras de Ciudades:* Dónde está geográficamente el mayor riesgo.
    *   *Efectividad por Negociador:* Ranking interno de asesores según su impacto predictivo.
3.  **🎯 Orquestador Omnicanal:** 
    *   Tu **herramienta de acción diaria**. Es una tabla dinámica descargable donde se prioriza a los clientes de mayor a menor probabilidad. Te indica a quién llamar primero y mediante qué canal para maximizar resultados, con capacidad de filtrar por Ciudad o Perfil.

---

## 5. Mantenimiento y Extensibilidad
- Las lógicas de costos (Ej: Costo de SMS) se pueden modificar directamente en el diccionario `costos_canal` dentro de `app.py`.
- Si se desea conectar este simulador a una base de datos real (SQL Server, AWS, PostgreSQL), bastará con reemplazar el generador de la **TAREA 1** por funciones nativas como `pd.read_sql()` u conectores ODBC.
