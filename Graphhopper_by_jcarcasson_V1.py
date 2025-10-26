import requests
import json
import webbrowser
import os
import sys
from datetime import datetime

# Configuración de la API
API_KEY = "65a81cbf-8b33-4a4b-93f0-da54a60b65f5"
BASE_URL = "https://graphhopper.com/api/1/route"

# Diccionario para traducir instrucciones al español
TRADUCCIONES_INSTRUCCIONES = {
    "turn left": "gire a la izquierda",
    "turn right": "gire a la derecha",
    "turn slight left": "gire ligeramente a la izquierda",
    "turn slight right": "gire ligeramente a la derecha",
    "turn sharp left": "gire bruscamente a la izquierda",
    "turn sharp right": "gire bruscamente a la derecha",
    "continue": "continúe",
    "keep left": "manténgase a la izquierda",
    "keep right": "manténgase a la derecha",
    "arrive": "llegue",
    "roundabout": "rotonda",
    "reached": "ha llegado",
    "destination": "destino",
    "take": "toma",
    "toward": "hacia ruta",
    "and": "y",
    "drive": "maneja"
}

def obtener_directorio_ejecucion():
    """Obtiene el directorio donde se está ejecutando el programa"""
    if getattr(sys, 'frozen', False):
        # Si está compilado como ejecutable
        return os.path.dirname(sys.executable)
    else:
        # Si se ejecuta como script
        return os.path.dirname(os.path.abspath(__file__))

def traducir_instruccion(texto):
    """Traduce instrucciones básicas de inglés a español"""
    texto_lower = texto.lower()
    for ingles, espanol in TRADUCCIONES_INSTRUCCIONES.items():
        if ingles in texto_lower:
            texto_lower = texto_lower.replace(ingles, espanol)
    return texto_lower.capitalize()

def obtener_coordenadas(ubicacion):
    """
    Convierte una dirección o ciudad en coordenadas usando la API de Geocoding
    """
    geocoding_url = "https://graphhopper.com/api/1/geocode"
    params = {
        "q": ubicacion,
        "key": API_KEY,
        "limit": 1,
        "locale": "es"
    }
    
    try:
        response = requests.get(geocoding_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("hits") and len(data["hits"]) > 0:
            punto = data["hits"][0]["point"]
            return punto["lat"], punto["lng"]
        else:
            return None
    except requests.exceptions.Timeout:
        print("Error: Tiempo de espera agotado. Verifique su conexión a internet.")
        return None
    except requests.exceptions.ConnectionError:
        print("Error: No se pudo conectar al servidor. Verifique su conexión a internet.")
        return None
    except Exception as e:
        print(f"Error al obtener coordenadas: {e}")
        return None

def calcular_ruta(lat_origen, lon_origen, lat_destino, lon_destino):
    """
    Calcula la ruta entre dos puntos usando la API de GraphHopper
    """
    params = {
        "point": [f"{lat_origen},{lon_origen}", f"{lat_destino},{lon_destino}"],
        "vehicle": "car",
        "locale": "es",
        "instructions": "true",
        "calc_points": "true",
        "key": API_KEY
    }
    
    try:
        response = requests.get(BASE_URL, params=params, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        print("Error: Tiempo de espera agotado al calcular la ruta.")
        return None
    except requests.exceptions.ConnectionError:
        print("Error: No se pudo conectar al servidor.")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error en la solicitud: {e}")
        return None

def generar_mapa_html(lat_origen, lon_origen, lat_destino, lon_destino, ruta_data, nombre_origen, nombre_destino):
    """
    Genera un archivo HTML con el mapa interactivo de la ruta con instrucciones paso a paso
    """
    # Extraer información de la ruta
    puntos = []
    instrucciones_html = []
    distancia_total = 0
    tiempo_total = 0
    
    if ruta_data and "paths" in ruta_data and len(ruta_data["paths"]) > 0:
        ruta = ruta_data["paths"][0]
        
        # Obtener puntos de la ruta
        if "points" in ruta and "coordinates" in ruta["points"]:
            puntos = ruta["points"]["coordinates"]
        
        # Obtener información total
        distancia_total = ruta.get("distance", 0) / 1000
        tiempo_total = ruta.get("time", 0) / 60000
        
        # Procesar instrucciones
        if "instructions" in ruta:
            for i, instruccion in enumerate(ruta["instructions"], 1):
                texto = instruccion.get("text", "")
                distancia = instruccion.get("distance", 0) / 1000
                tiempo = instruccion.get("time", 0) / 60000
                
                interval = instruccion.get("interval", [])
                lat_instr = None
                lon_instr = None
                
                if interval and len(interval) > 0 and interval[0] < len(puntos):
                    punto_instr = puntos[interval[0]]
                    lon_instr = punto_instr[0]
                    lat_instr = punto_instr[1]
                
                texto_espanol = traducir_instruccion(texto)
                
                icono = "🚗"
                if "izquierda" in texto_espanol.lower():
                    icono = "⬅️"
                elif "derecha" in texto_espanol.lower():
                    icono = "➡️"
                elif "continúe" in texto_espanol.lower() or "siga" in texto_espanol.lower():
                    icono = "⬆️"
                elif "rotonda" in texto_espanol.lower():
                    icono = "🔄"
                elif "llegue" in texto_espanol.lower() or "destino" in texto_espanol.lower():
                    icono = "🎯"
                
                instrucciones_html.append({
                    "numero": i,
                    "texto": texto_espanol,
                    "distancia": f"{distancia:.2f}" if distancia > 0 else "0.00",
                    "tiempo": f"{tiempo:.2f}" if tiempo > 0 else "0.00",
                    "icono": icono,
                    "lat": lat_instr,
                    "lon": lon_instr
                })
    
    centro_lat = (lat_origen + lat_destino) / 2
    centro_lon = (lon_origen + lon_destino) / 2
    
    linea_ruta = []
    for punto in puntos:
        linea_ruta.append([punto[0], punto[1]])
    
    instrucciones_list = ""
    for instr in instrucciones_html:
        lat_attr = f"data-lat='{instr['lat']}' data-lon='{instr['lon']}'" if instr['lat'] and instr['lon'] else ""
        clase_click = "clickable" if instr['lat'] and instr['lon'] else ""
        
        instrucciones_list += f"""
        <div class="instruccion {clase_click}" {lat_attr} onclick="centrarEnInstruccion(this)">
            <div class="instruccion-numero">{instr['icono']} {instr['numero']}</div>
            <div class="instruccion-detalles">
                <div class="instruccion-texto">{instr['texto']}</div>
                <div class="instruccion-info">
                    📏 {instr['distancia']} km | ⏱️ {instr['tiempo']} min
                </div>
            </div>
        </div>
        """
    
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Ruta: {nombre_origen} → {nombre_destino}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; display: flex; height: 100vh; overflow: hidden; }}
        #panel-instrucciones {{ width: 400px; background: #f8f9fa; overflow-y: auto; box-shadow: 2px 0 10px rgba(0,0,0,0.1); z-index: 1000; }}
        #map {{ flex: 1; height: 100vh; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; }}
        .header h2 {{ font-size: 20px; margin-bottom: 10px; }}
        .header-info {{ font-size: 13px; opacity: 0.9; }}
        .resumen {{ background: white; padding: 15px 20px; border-bottom: 3px solid #667eea; }}
        .resumen-item {{ display: flex; justify-content: space-between; margin: 8px 0; font-size: 14px; }}
        .resumen-label {{ color: #666; font-weight: 500; }}
        .resumen-valor {{ color: #333; font-weight: bold; }}
        .instrucciones-container {{ padding: 10px; }}
        .instruccion {{ background: white; border-radius: 8px; padding: 15px; margin-bottom: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); display: flex; gap: 12px; transition: all 0.3s ease; }}
        .instruccion.clickable {{ cursor: pointer; }}
        .instruccion.clickable:hover {{ transform: translateX(5px); box-shadow: 0 4px 8px rgba(0,0,0,0.15); background: #f0f7ff; }}
        .instruccion-numero {{ font-size: 24px; min-width: 40px; text-align: center; }}
        .instruccion-detalles {{ flex: 1; }}
        .instruccion-texto {{ color: #333; font-size: 14px; font-weight: 500; margin-bottom: 5px; line-height: 1.4; }}
        .instruccion-info {{ color: #666; font-size: 12px; }}
        .marker-popup {{ text-align: center; }}
        .marker-popup h4 {{ margin: 0 0 5px 0; color: #333; }}
        .marker-popup p {{ margin: 3px 0; font-size: 12px; color: #666; }}
        .instruccion.activa {{ border-left: 4px solid #667eea; background: #e8eaf6; }}
        @media (max-width: 768px) {{ body {{ flex-direction: column; }} #panel-instrucciones {{ width: 100%; height: 40vh; }} #map {{ height: 60vh; }} }}
    </style>
</head>
<body>
    <div id="panel-instrucciones">
        <div class="header">
            <h2>🗺️ Ruta de Navegación</h2>
            <div class="header-info">
                <div>📍 <strong>Desde:</strong> {nombre_origen}</div>
                <div>🎯 <strong>Hasta:</strong> {nombre_destino}</div>
                <div>🕐 {datetime.now().strftime("%d/%m/%Y %H:%M")}</div>
            </div>
        </div>
        <div class="resumen">
            <div class="resumen-item"><span class="resumen-label">Distancia Total:</span><span class="resumen-valor">{distancia_total:.2f} km</span></div>
            <div class="resumen-item"><span class="resumen-label">Tiempo Estimado:</span><span class="resumen-valor">{tiempo_total:.2f} min ({tiempo_total/60:.2f} hrs)</span></div>
            <div class="resumen-item"><span class="resumen-label">Instrucciones:</span><span class="resumen-valor">{len(instrucciones_html)} pasos</span></div>
        </div>
        <div class="instrucciones-container">
            <h3 style="padding: 10px 5px; color: #333; font-size: 16px;">📋 Instrucciones Paso a Paso</h3>
            {instrucciones_list}
        </div>
    </div>
    <div id="map"></div>
    <script>
        var map = L.map('map').setView([{centro_lat}, {centro_lon}], 10);
        L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{attribution: '© OpenStreetMap contributors', maxZoom: 19}}).addTo(map);
        var iconoOrigen = L.divIcon({{className: 'custom-icon', html: '<div style="background-color: #4CAF50; width: 35px; height: 35px; border-radius: 50%; border: 3px solid white; box-shadow: 0 2px 5px rgba(0,0,0,0.3); display: flex; align-items: center; justify-content: center; font-size: 18px;">🏁</div>', iconSize: [35, 35], iconAnchor: [17, 17]}});
        var iconoDestino = L.divIcon({{className: 'custom-icon', html: '<div style="background-color: #F44336; width: 35px; height: 35px; border-radius: 50%; border: 3px solid white; box-shadow: 0 2px 5px rgba(0,0,0,0.3); display: flex; align-items: center; justify-content: center; font-size: 18px;">🎯</div>', iconSize: [35, 35], iconAnchor: [17, 17]}});
        var markerOrigen = L.marker([{lat_origen}, {lon_origen}], {{icon: iconoOrigen}}).addTo(map);
        markerOrigen.bindPopup('<div class="marker-popup"><h4>🏁 Punto de Origen</h4><p>{nombre_origen}</p></div>');
        var markerDestino = L.marker([{lat_destino}, {lon_destino}], {{icon: iconoDestino}}).addTo(map);
        markerDestino.bindPopup('<div class="marker-popup"><h4>🎯 Punto de Destino</h4><p>{nombre_destino}</p></div>');
        var rutaPuntos = {json.dumps(linea_ruta)};
        var marcadoresInstrucciones = [];
        if (rutaPuntos.length > 0) {{
            var rutaLatLng = rutaPuntos.map(function(punto) {{ return [punto[1], punto[0]]; }});
            var polyline = L.polyline(rutaLatLng, {{color: '#667eea', weight: 6, opacity: 0.8, smoothFactor: 1}}).addTo(map);
            map.fitBounds(polyline.getBounds(), {{padding: [50, 50]}});
        }}
        var instrucciones = {json.dumps(instrucciones_html)};
        instrucciones.forEach(function(instr) {{
            if (instr.lat && instr.lon) {{
                var iconoInstruccion = L.divIcon({{className: 'instruccion-marker', html: '<div style="background-color: white; width: 24px; height: 24px; border-radius: 50%; border: 2px solid #667eea; box-shadow: 0 2px 4px rgba(0,0,0,0.2); display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: bold; color: #667eea;">' + instr.numero + '</div>', iconSize: [24, 24], iconAnchor: [12, 12]}});
                var marker = L.marker([instr.lat, instr.lon], {{icon: iconoInstruccion}}).addTo(map);
                marker.bindPopup('<div class="marker-popup"><h4>' + instr.icono + ' Paso ' + instr.numero + '</h4><p>' + instr.texto + '</p><p><strong>' + instr.distancia + ' km | ' + instr.tiempo + ' min</strong></p></div>');
                marcadoresInstrucciones.push(marker);
            }}
        }});
        function centrarEnInstruccion(elemento) {{
            var lat = parseFloat(elemento.getAttribute('data-lat'));
            var lon = parseFloat(elemento.getAttribute('data-lon'));
            if (lat && lon) {{
                document.querySelectorAll('.instruccion').forEach(function(el) {{ el.classList.remove('activa'); }});
                elemento.classList.add('activa');
                map.setView([lat, lon], 16, {{animate: true, duration: 1}});
                var numero = parseInt(elemento.querySelector('.instruccion-numero').textContent.match(/\\d+/)[0]);
                if (marcadoresInstrucciones[numero - 1]) {{ marcadoresInstrucciones[numero - 1].openPopup(); }}
            }}
        }}
    </script>
</body>
</html>"""
    
    directorio = obtener_directorio_ejecucion()
    nombre_archivo = f"ruta_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    ruta_completa = os.path.join(directorio, nombre_archivo)
    
    with open(ruta_completa, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    return ruta_completa

def abrir_en_navegador(archivo):
    """Abre el archivo HTML en el navegador predeterminado"""
    webbrowser.open('file://' + archivo)

def mostrar_ruta(data, lat_origen, lon_origen, lat_destino, lon_destino, nombre_origen, nombre_destino):
    """Muestra la información de la ruta calculada"""
    if not data or "paths" not in data or len(data["paths"]) == 0:
        print("No se pudo calcular la ruta.")
        return
    
    ruta = data["paths"][0]
    distancia_km = ruta["distance"] / 1000
    tiempo_min = ruta["time"] / 60000
    
    print("\n" + "="*60)
    print("INFORMACIÓN DE LA RUTA")
    print("="*60)
    print(f"Distancia total: {distancia_km:.2f} km")
    print(f"Tiempo estimado: {tiempo_min:.2f} minutos ({tiempo_min/60:.2f} horas)")
    print("="*60)
    
    if "instructions" in ruta:
        print("\nINSTRUCCIONES PASO A PASO:")
        print("-"*60)
        
        for i, instruccion in enumerate(ruta["instructions"], 1):
            texto = instruccion.get("text", "")
            distancia = instruccion.get("distance", 0) / 1000
            tiempo = instruccion.get("time", 0) / 60000
            texto_espanol = traducir_instruccion(texto)
            
            print(f"\n{i}. {texto_espanol}")
            if distancia > 0:
                print(f"   Distancia: {distancia:.2f} km")
            if tiempo > 0:
                print(f"   Tiempo: {tiempo:.2f} minutos")
        
        print("-"*60)
    
    print("\n🗺️  Generando mapa visual de la ruta con instrucciones...")
    try:
        archivo_mapa = generar_mapa_html(lat_origen, lon_origen, lat_destino, lon_destino, data, nombre_origen, nombre_destino)
        print(f"✅ Mapa guardado como: {os.path.basename(archivo_mapa)}")
        print(f"📁 Ubicación: {archivo_mapa}")
        
        abrir = input("\n¿Desea abrir el mapa en el navegador? (s/n): ").strip().lower()
        if abrir in ['s', 'si', 'sí', 'yes']:
            abrir_en_navegador(archivo_mapa)
            print("🌐 Mapa abierto en el navegador")
            print("\n💡 Haz clic en cada instrucción del panel izquierdo para ver su ubicación en el mapa")
        else:
            print(f"💡 Puede abrir el mapa manualmente desde: {archivo_mapa}")
    except Exception as e:
        print(f"⚠️  Error al generar el mapa visual: {e}")

def main():
    """Función principal del programa"""
    print("="*60)
    print("SISTEMA DE RUTAS CON GRAPHHOPPER By Jonathan Carcasson")
    print("="*60)
    print("Ingrese 's' o 'salir' en cualquier momento para terminar")
    print("="*60)
    
    while True:
        print("\n")
        origen = input("Ingrese la ubicación de ORIGEN (ciudad o dirección): ").strip()
        
        if origen.lower() in ['s', 'salir']:
            print("\n¡Hasta luego! Saliendo del programa...")
            break
        
        if not origen:
            print("Error: Debe ingresar una ubicación de origen.")
            continue
        
        destino = input("Ingrese la ubicación de DESTINO (ciudad o dirección): ").strip()
        
        if destino.lower() in ['s', 'salir']:
            print("\n¡Hasta luego! Saliendo del programa...")
            break
        
        if not destino:
            print("Error: Debe ingresar una ubicación de destino.")
            continue
        
        print("\nBuscando coordenadas...")
        coord_origen = obtener_coordenadas(origen)
        
        if not coord_origen:
            print(f"No se pudo encontrar la ubicación: {origen}")
            continue
        
        coord_destino = obtener_coordenadas(destino)
        
        if not coord_destino:
            print(f"No se pudo encontrar la ubicación: {destino}")
            continue
        
        print(f"Origen encontrado: {coord_origen[0]:.6f}, {coord_origen[1]:.6f}")
        print(f"Destino encontrado: {coord_destino[0]:.6f}, {coord_destino[1]:.6f}")
        
        print("\nCalculando ruta...")
        resultado = calcular_ruta(coord_origen[0], coord_origen[1], coord_destino[0], coord_destino[1])
        
        if resultado:
            mostrar_ruta(resultado, coord_origen[0], coord_origen[1], coord_destino[0], coord_destino[1], origen, destino)
        else:
            print("No se pudo calcular la ruta. Verifique su conexión o API key.")
        
        print("\n")
        continuar = input("¿Desea calcular otra ruta? (s=sí, n=no o 'salir'): ").strip().lower()
        
        if continuar in ['n', 'no', 'salir']:
            print("\n¡Hasta luego! Saliendo del programa...")
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nPrograma interrumpido por el usuario. ¡Hasta luego!")
    except Exception as e:
        print(f"\nError inesperado: {e}")
        input("\nPresione Enter para cerrar...")