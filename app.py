import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from sklearn.cluster import KMeans
from sklearn.tree import DecisionTreeRegressor
from sklearn.preprocessing import StandardScaler, LabelEncoder
import warnings
warnings.filterwarnings('ignore')

# ---------------------------------------------------------
# CONFIGURACIÓN DE LA PÁGINA
# ---------------------------------------------------------
st.set_page_config(
    page_title="Ecosistema Analítico de Cobranza | Data-Driven",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados para premium UI
st.markdown("""
<style>
    .metric-card {
        background-color: #1E1E2F;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        border-left: 5px solid #00F2FE;
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: bold;
        color: #FFFFFF;
    }
    .metric-label {
        font-size: 1rem;
        color: #A0AEC0;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# TAREA 1: GENERACIÓN DE DATOS FICTICIOS (SIMULADOR)
# ---------------------------------------------------------
class DebtDataGenerator:
    def __init__(self, num_clients=1000):
        self.num_clients = num_clients
        self.np_random = np.random.RandomState(42)
        
    def generate_all(self):
        df_consolidado = self._generate_consolidado()
        df_portafolio = self._generate_portafolio(df_consolidado)
        df_gestiones = self._generate_gestiones(df_consolidado)
        df_logs = self._generate_logs(df_consolidado)
        return df_consolidado, df_portafolio, df_gestiones, df_logs

    def _generate_consolidado(self):
        ciudades = ['Bogotá', 'Medellín', 'Cali', 'Barranquilla', 'Cartagena', 'Bucaramanga']
        marcas = ['Tarjeta Crédito Clásica', 'Tarjeta Crédito Gold', 'Crédito Vehículo', 'Préstamo Libre Inversión', 'Microcrédito']
        estratos = ['1', '2', '3', '4', '5', '6']
        
        ids = np.arange(10000, 10000 + self.num_clients)
        
        # Generar fechas de nacimiento y edades
        edades = self.np_random.randint(18, 75, size=self.num_clients)
        fechas_nac = [datetime.today() - timedelta(days=int(e*365.25)) for e in edades]
        
        data = {
            'id_cliente': ids,
            'nombre_cliente': [f'Cliente_{i}' for i in range(self.num_clients)],
            'monto_deuda': self.np_random.lognormal(mean=14.5, sigma=1.2, size=self.num_clients).round(2), # Deuda sesgada a valores menores pero con colas largas
            'dias_mora_inicial': self.np_random.randint(1, 180, size=self.num_clients),
            'fecha_ultimo_pago_real': [datetime.today() - timedelta(days=int(d)) for d in self.np_random.randint(5, 200, size=self.num_clients)],
            'primer_pago_defecto': self.np_random.choice(['FPD', 'SPD', 'No'], p=[0.15, 0.10, 0.75], size=self.num_clients),
            'marca': self.np_random.choice(marcas, size=self.num_clients),
            'ciudad': self.np_random.choice(ciudades, p=[0.4, 0.2, 0.15, 0.1, 0.08, 0.07], size=self.num_clients),
            'estrato': self.np_random.choice(estratos, p=[0.2, 0.35, 0.25, 0.1, 0.07, 0.03], size=self.num_clients),
            'fecha_nacimiento': fechas_nac,
            'edad': edades
        }
        return pd.DataFrame(data)

    def _generate_portafolio(self, df_cons):
        data = {
            'id_cliente': df_cons['id_cliente'],
            'fecha_corte': [datetime.today().date()] * self.num_clients,
            'saldo_pendiente_hoy': df_cons['monto_deuda'] * self.np_random.uniform(0.9, 1.1, size=self.num_clients),
            'estado_mora_actual': pd.cut(df_cons['dias_mora_inicial'], bins=[-1, 30, 60, 90, 120, 999], labels=['1-30', '31-60', '61-90', '91-120', '>120'])
        }
        return pd.DataFrame(data)

    def _generate_gestiones(self, df_cons):
        comentarios = [
            "Pago mañana sin falta", "Me quedé sin empleo", 
            "Desconozco ese saldo, hay una disputa", "Interesado en acordar plan de pagos",
            "No contesta, buzón de voz", "Número equivocado", "Pagaré a fin de mes"
        ]
        negociadores = ['Asesor Alfa', 'Asesor Beta', 'Asesor Gamma', 'Asesor Delta', 'IVR Automático']
        
        num_gestiones = int(self.num_clients * 2.5) # Promedio 2.5 gestiones por cliente
        ids_gestiones = self.np_random.choice(df_cons['id_cliente'], size=num_gestiones)
        
        data = {
            'id_cliente': ids_gestiones,
            'fecha_gestion': [datetime.today() - timedelta(days=int(d)) for d in self.np_random.randint(1, 30, size=num_gestiones)],
            'comentario_texto': self.np_random.choice(comentarios, size=num_gestiones),
            'negociador': self.np_random.choice(negociadores, p=[0.3, 0.25, 0.2, 0.15, 0.1], size=num_gestiones)
        }
        df = pd.DataFrame(data)
        
        # Logica de promesas basada en comentario
        df['compromiso_generado'] = df['comentario_texto'].apply(lambda x: 'Sí' if 'Pago mañana' in x or 'acordar' in x or 'fin de mes' in x else 'No')
        # Si se generó compromiso, un 40% se cumple aleatoriamente
        df['compromiso_cumplido'] = df.apply(lambda row: 'Sí' if row['compromiso_generado']=='Sí' and self.np_random.rand() > 0.6 else 'No', axis=1)
        
        return df

    def _generate_logs(self, df_cons):
        canales = ['WhatsApp', 'SMS', 'Teléfono']
        estados = ['Leído', 'Entregado', 'No contestado', 'Contestado']
        
        num_logs = int(self.num_clients * 4) # 4 interacciones por cliente en promedio
        ids_logs = self.np_random.choice(df_cons['id_cliente'], size=num_logs)
        
        data = {
            'id_cliente': ids_logs,
            'canal': self.np_random.choice(canales, size=num_logs),
            'intentos_48h': self.np_random.randint(1, 5, size=num_logs),
            'estado_entrega': self.np_random.choice(estados, size=num_logs),
            'hora_contacto': self.np_random.randint(7, 21, size=num_logs) # de 7am a 8pm
        }
        return pd.DataFrame(data)

# ---------------------------------------------------------
# TAREA 2: INGESTA Y PIPELINE DE MACHINE LEARNING
# ---------------------------------------------------------
class MLPipeline:
    def __init__(self, cons, portafolio, gestiones, logs):
        self.cons = cons
        self.portafolio = portafolio
        self.gestiones = gestiones
        self.logs = logs
        
    def execute(self):
        df = self.fase_a_ingesta()
        df = self.fase_b_ml(df)
        df, df_logs_agg, df_canales = self.fase_c_estrategia(df)
        return df, df_logs_agg, df_canales

    def fase_a_ingesta(self):
        # Merge principal
        df = pd.merge(self.cons, self.portafolio, on='id_cliente', how='inner')
        
        # Tracking de gestiones
        gest_resumen = self.gestiones.groupby('id_cliente').agg({
            'compromiso_generado': lambda x: (x == 'Sí').sum(),
            'compromiso_cumplido': lambda x: (x == 'Sí').sum()
        }).reset_index()
        
        gest_resumen['efectividad_promesa_previa'] = np.where(
            gest_resumen['compromiso_generado'] > 0,
            gest_resumen['compromiso_cumplido'] / gest_resumen['compromiso_generado'],
            0 # Sin comportamiento previo / no cumple
        )
        
        df = pd.merge(df, gest_resumen, on='id_cliente', how='left').fillna({
            'compromiso_generado': 0, 'compromiso_cumplido': 0, 'efectividad_promesa_previa': 0
        })
        
        # Logs: Tasa respuesta
        logs_resp = self.logs.copy()
        logs_resp['fue_efectivo'] = logs_resp['estado_entrega'].isin(['Leído', 'Contestado']).astype(int)
        tasa_resp = logs_resp.groupby('id_cliente')['fue_efectivo'].mean().reset_index()
        tasa_resp.rename(columns={'fue_efectivo': 'tasa_respuesta_general'}, inplace=True)
        
        df = pd.merge(df, tasa_resp, on='id_cliente', how='left').fillna({'tasa_respuesta_general': 0})
        return df

    def fase_b_ml(self, df):
        # 1. Feature Engineering
        df['Recencia_Pago'] = (pd.to_datetime('today') - pd.to_datetime(df['fecha_ultimo_pago_real'])).dt.days
        
        # Intensidad de contacto 48h
        int_cont = self.logs.groupby('id_cliente')['intentos_48h'].sum().reset_index()
        df = pd.merge(df, int_cont, on='id_cliente', how='left').fillna({'intentos_48h': 0})
        df.rename(columns={'intentos_48h': 'Intensidad_Contacto'}, inplace=True)
        
        # Sentiment Score a partir del último comentario
        ult_gestion = self.gestiones.sort_values('fecha_gestion').groupby('id_cliente').last().reset_index()
        
        def assign_sentiment(text):
            text = text.lower() if isinstance(text, str) else ""
            if 'empleo' in text or 'disputa' in text: return 1 # Riesgo Alto
            if 'pago' in text or 'acordar' in text or 'fin de mes' in text: return 3 # Propensión Alta
            return 2 # Riesgo Medio
            
        ult_gestion['Sentiment_Score'] = ult_gestion['comentario_texto'].apply(assign_sentiment)
        df = pd.merge(df, ult_gestion[['id_cliente', 'Sentiment_Score', 'negociador']], on='id_cliente', how='left')
        df['Sentiment_Score'] = df['Sentiment_Score'].fillna(2)
        df['negociador'] = df['negociador'].fillna('Sin Gestión')

        # 2. RFM Segmentación y Clustering K-Means
        features_cluster = ['Recencia_Pago', 'compromiso_generado', 'monto_deuda', 'edad']
        X_cluster = df[features_cluster].fillna(0)
        
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X_cluster)
        
        kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
        df['Cluster_ID'] = kmeans.fit_predict(X_scaled)
        
        cluster_names = {
            0: 'Pagadores Crónicos',
            1: 'Jóvenes Alto Riesgo',
            2: 'Deudores Inubicables',
            3: 'Altos Montos Disputados'
        }
        df['Perfil_Comportamiento'] = df['Cluster_ID'].map(cluster_names)

        # 3. Scoring Probabilidad de Recaudo (Decision Tree Sintético)
        # Generar target sintético basado en reglas para poder entrenar
        target_simulado = (
            (df['efectividad_promesa_previa'] * 0.3) + 
            (df['tasa_respuesta_general'] * 0.2) + 
            (np.where(df['Sentiment_Score']==3, 0.3, 0)) - 
            (df['Recencia_Pago'] / df['Recencia_Pago'].max() * 0.2)
        )
        target_simulado = np.clip(target_simulado * 100 + 10, 0, 100) # Escalar a 0-100
        
        features_model = ['Recencia_Pago', 'Intensidad_Contacto', 'Sentiment_Score', 'efectividad_promesa_previa', 'edad', 'monto_deuda']
        X = df[features_model].fillna(0)
        y = target_simulado
        
        dt = DecisionTreeRegressor(max_depth=5, random_state=42)
        dt.fit(X, y)
        
        df['Probabilidad_Recaudo'] = dt.predict(X).round(1)
        
        # 4. Flujos Automáticos
        df['Accion_Sugerida'] = 'Gestión Estándar'
        df.loc[(df['Probabilidad_Recaudo'] > 80) & (df['monto_deuda'] < 500000), 'Accion_Sugerida'] = 'Campaña SMS/WhatsApp'
        df.loc[df['Probabilidad_Recaudo'] < 30, 'Accion_Sugerida'] = 'Visita Terreno / Cobranza Jurídica'
        df.loc[df['Sentiment_Score'] == 1, 'Accion_Sugerida'] = 'Manejo de Objeciones (Senior)'
        
        return df

    def fase_c_estrategia(self, df):
        # Prime Time
        self.logs['fue_efectivo'] = self.logs['estado_entrega'].isin(['Leído', 'Contestado']).astype(int)
        prime_time_df = self.logs.groupby(['hora_contacto', 'canal'])['fue_efectivo'].mean().reset_index()
        
        # Canal Optimo por cliente
        canal_resp = self.logs.groupby(['id_cliente', 'canal'])['fue_efectivo'].mean().unstack().fillna(0)
        
        def asignar_canal_optimo(row):
            if 'WhatsApp' in row and row['WhatsApp'] >= 0.8 and row.get('Teléfono', 0) == 0:
                return 'Solo Digital (WhatsApp)'
            elif 'SMS' in row and row['SMS'] >= 0.8:
                return 'Solo Digital (SMS)'
            elif 'Teléfono' in row and row['Teléfono'] > 0.5:
                return 'Teleoperador Tradicional'
            else:
                return 'Omnicanal Secuencial'
                
        canal_resp['Canal_Optimo'] = canal_resp.apply(asignar_canal_optimo, axis=1)
        df = pd.merge(df, canal_resp[['Canal_Optimo']], on='id_cliente', how='left')
        df['Canal_Optimo'] = df['Canal_Optimo'].fillna('Omnicanal Secuencial')
        
        return df, prime_time_df, canal_resp

# ---------------------------------------------------------
# UI STREAMLIT
# ---------------------------------------------------------
@st.cache_data
def load_and_process_data():
    gen = DebtDataGenerator(num_clients=2000)
    cons, port, gest, logs = gen.generate_all()
    
    pipeline = MLPipeline(cons, port, gest, logs)
    df_final, df_prime, df_canales = pipeline.execute()
    return df_final, df_prime, gest

df, df_prime, df_gestiones = load_and_process_data()

# HEADER
st.title("💸 Ecosistema Analítico de Cobranza | Data-Driven")
st.markdown("Plataforma de maximización de flujo de caja y minimización de roll rate mediante Machine Learning.")

# =====================================================================
# SECCIÓN 1: KPIs OPERATIVOS Y DE NEGOCIO
# =====================================================================
st.markdown("### 📊 Métricas Clave de Negocio")
col1, col2, col3, col4 = st.columns(4)

# Cálculos Base
total_cuentas = len(df)
cuentas_contactadas = df[df['tasa_respuesta_general'] > 0].shape[0]
porc_contacto = (cuentas_contactadas / total_cuentas) * 100 if total_cuentas > 0 else 0

cuentas_rpc = int(cuentas_contactadas * 0.85)
porc_rpc = (cuentas_rpc / total_cuentas) * 100 if total_cuentas > 0 else 0

total_promesas = df['compromiso_generado'].sum()
cumplidas = df['compromiso_cumplido'].sum()

cuentas_con_promesa = (df['compromiso_generado'] > 0).sum()
conv_acuerdos = (cuentas_con_promesa / cuentas_rpc * 100) if cuentas_rpc > 0 else 0

pdp = (cumplidas / total_promesas * 100) if total_promesas > 0 else 0
fpd_spd = (df['primer_pago_defecto'].isin(['FPD', 'SPD']).sum() / len(df)) * 100

costos_canal = {'Solo Digital (WhatsApp)': 150, 'Solo Digital (SMS)': 50, 'Teleoperador Tradicional': 2500, 'Omnicanal Secuencial': 1500}
df['Costo_Estimado'] = df['Canal_Optimo'].map(costos_canal)
recaudo_esperado = (df['monto_deuda'] * (df['Probabilidad_Recaudo']/100)).sum()
roi_estimado = recaudo_esperado / df['Costo_Estimado'].sum()

deuda_total = df['saldo_pendiente_hoy'].sum()

def format_cop(valor):
    return f"${valor:,.0f} COP"

def render_metric(col, label, value):
    col.markdown(f"""
        <div class="metric-card" style="margin-bottom: 15px;">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
        </div>
    """, unsafe_allow_html=True)

render_metric(col1, "Portafolio Mora", format_cop(deuda_total))
render_metric(col2, "Recaudo Esperado", format_cop(recaudo_esperado))
render_metric(col3, "CPE (ROI)", f"{roi_estimado:.1f}x")
render_metric(col4, "Tasa FPD/SPD", f"{fpd_spd:.1f}%")

c1, c2, c3, c4 = st.columns(4)
render_metric(c1, "Cobertura (Contacto)", f"{porc_contacto:.1f}%")
render_metric(c2, "Hit Rate (RPC)", f"{porc_rpc:.1f}%")
render_metric(c3, "Conversión Acuerdos", f"{conv_acuerdos:.1f}%")
render_metric(c4, "Efectividad (PDP)", f"{pdp:.1f}%")

st.write("---")

st.markdown("### 💡 Insights y Recomendaciones Estratégicas")
i1, i2, i3 = st.columns(3)

i1.info(f"**🎯 Optimización de Conversión:**\n\nCon una conversión del {conv_acuerdos:.1f}%, el volumen de acuerdos es sólido. Para aumentarlo, despliega recordatorios por SMS interactivos en horas pico para los 'Jóvenes Alto Riesgo' previo a la llamada telefónica.")
i2.warning(f"**⚡ Alerta de Roll Rate:**\n\nEl {fpd_spd:.1f}% de la mora está en etapas muy tempranas (FPD/SPD). Implementar bots resolutivos de WhatsApp en el día 1 de mora evitará el deterioro de estas carteras hacia tramos más pesados.")
i3.success(f"**💰 Maximización de ROI:**\n\nEl ecosistema estima un retorno operativo de {roi_estimado:.1f}x veces el costo de gestión. Segmentar el portafolio de bajo monto exclusivamente a SMS/WhatsApp es el mayor driver de esta rentabilidad.")

st.write("---")

# =====================================================================
# TABS PRINCIPALES
# =====================================================================
tab1, tab2, tab3 = st.tabs(["🧩 Visión Global & Demografía", "⚡ Desempeño Operativo & Geografía", "🎯 Orquestador Omnicanal"])

with tab1:
    st.subheader("Segmentación y Distribución del Portafolio")
    c1, c2 = st.columns(2)
    
    with c1:
        # Gráfico Dispersión de Clusters
        fig_cluster = px.scatter(
            df, x='Recencia_Pago', y='monto_deuda', color='Perfil_Comportamiento',
            size='Probabilidad_Recaudo', hover_data=['edad', 'estrato'],
            title="Clustering K-Means: Perfiles de Riesgo",
            template="plotly_dark",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        st.plotly_chart(fig_cluster, use_container_width=True)

    with c2:
        # Volumen por Rango de Probabilidad
        bins = [0, 30, 70, 100]
        labels = ['Baja (0-30%)', 'Media (31-70%)', 'Alta (71-100%)']
        df['Rango_Probabilidad'] = pd.cut(df['Probabilidad_Recaudo'], bins=bins, labels=labels)
        
        prob_dist = df['Rango_Probabilidad'].value_counts().reset_index()
        prob_dist.columns = ['Rango', 'Volumen']
        fig_prob = px.bar(
            prob_dist, x='Rango', y='Volumen', color='Rango',
            title="Distribución de Clientes por Probabilidad de Recaudo",
            template="plotly_dark", text='Volumen'
        )
        st.plotly_chart(fig_prob, use_container_width=True)
        
    c3, c4 = st.columns(2)
    with c3:
        # Distribución de Edades
        fig_edad = px.histogram(df, x='edad', nbins=30, color='Rango_Probabilidad', 
                                title="Distribución de Edad vs Probabilidad de Pago",
                                template="plotly_dark")
        st.plotly_chart(fig_edad, use_container_width=True)
        
    with c4:
        # Estrato y Marca
        fig_sunburst = px.sunburst(
            df, path=['marca', 'estrato', 'Perfil_Comportamiento'], 
            title="Jerarquía: Marca > Estrato > Perfil",
            template="plotly_dark"
        )
        st.plotly_chart(fig_sunburst, use_container_width=True)

with tab2:
    st.subheader("Efectividad Operativa y Geográfica")
    c1, c2 = st.columns(2)
    
    with c1:
        # Heatmap Prime Time
        prime_pivot = df_prime.pivot(index='hora_contacto', columns='canal', values='fue_efectivo').fillna(0)
        fig_heat = px.imshow(
            prime_pivot, text_auto=".2f", aspect="auto", 
            title="Heatmap: Prime Time de Contactabilidad (Hora vs Canal)",
            labels=dict(x="Canal", y="Hora del Día", color="Efectividad"),
            color_continuous_scale="Viridis",
            template="plotly_dark"
        )
        st.plotly_chart(fig_heat, use_container_width=True)
        
    with c2:
        # Desempeño Negociadores
        neg_desempeño = df.groupby('negociador')['Probabilidad_Recaudo'].mean().reset_index().sort_values(by='Probabilidad_Recaudo', ascending=False)
        fig_neg = px.bar(
            neg_desempeño, x='Probabilidad_Recaudo', y='negociador', orientation='h',
            title="Efectividad Promedio por Negociador (Scoring Predictivo)",
            color='Probabilidad_Recaudo', color_continuous_scale="Blues",
            template="plotly_dark"
        )
        st.plotly_chart(fig_neg, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        # Deuda por Ciudad
        ciudad_deuda = df.groupby('ciudad')['saldo_pendiente_hoy'].sum().reset_index()
        fig_mapa = px.bar(ciudad_deuda, x='ciudad', y='saldo_pendiente_hoy', color='ciudad',
                          title="Concentración de Deuda por Ciudad", template="plotly_dark")
        st.plotly_chart(fig_mapa, use_container_width=True)
        
    with c4:
        # CPE Bubble
        cpe_df = df.groupby('Canal_Optimo').agg(
            Volumen=('id_cliente', 'count'),
            Recaudo_Promedio=('monto_deuda', 'mean'),
            Costo_Promedio=('Costo_Estimado', 'mean')
        ).reset_index()
        fig_cpe = px.scatter(
            cpe_df, x='Costo_Promedio', y='Recaudo_Promedio', size='Volumen', color='Canal_Optimo',
            title="CPE: Costo del Canal vs Recaudo Esperado", template="plotly_dark"
        )
        st.plotly_chart(fig_cpe, use_container_width=True)

with tab3:
    st.subheader("Orquestador y Priorización de Clientes")
    st.markdown("Lista priorizada accionable para el motor de estrategias. Se ordenan los clientes de mayor a menor probabilidad de recaudo para optimizar los esfuerzos.")
    
    # Tabla dinámica
    columnas_mostrar = [
        'id_cliente', 'nombre_cliente', 'ciudad', 'monto_deuda', 'Probabilidad_Recaudo', 
        'Perfil_Comportamiento', 'Canal_Optimo', 'Accion_Sugerida', 'negociador'
    ]
    df_mostrar = df[columnas_mostrar].sort_values(by='Probabilidad_Recaudo', ascending=False)
    
    # Filtros para la tabla
    f_c1, f_c2 = st.columns(2)
    ciudad_filtro = f_c1.multiselect("Filtrar por Ciudad", df['ciudad'].unique())
    perfil_filtro = f_c2.multiselect("Filtrar por Perfil", df['Perfil_Comportamiento'].unique())
    
    if ciudad_filtro:
        df_mostrar = df_mostrar[df_mostrar['ciudad'].isin(ciudad_filtro)]
    if perfil_filtro:
        df_mostrar = df_mostrar[df_mostrar['Perfil_Comportamiento'].isin(perfil_filtro)]
        
    st.dataframe(
        df_mostrar.style.background_gradient(cmap='Greens', subset=['Probabilidad_Recaudo'])
                        .format({'monto_deuda': '${:,.0f} COP', 'Probabilidad_Recaudo': '{:.1f}%'}),
        width='stretch',
        height=500
    )
