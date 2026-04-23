import requests
import folium
from geopy.distance import geodesic

# Điền API Key thật của bạn vào đây nhé
OPENWEATHER_API_KEY = "YOUR API KEY HERE"

def get_coordinates(city_name):
    """Bước 1: Lấy tọa độ từ Nominatim"""
    url = f"https://nominatim.openstreetmap.org/search?q={city_name}&format=json&limit=1"
    # Dùng MSSV làm định danh để API không chặn
    headers = {'User-Agent': 'AlphaHorizons_Project_App/1.0 (24122039@student.hcmus.edu.vn)'}
    try:
        response = requests.get(url, headers=headers).json()
        if response:
            return float(response[0]['lat']), float(response[0]['lon'])
    except: return None, None

def get_weather(lat, lon):
    """Bước 2: Lấy thời tiết từ OpenWeather"""
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=metric"
    try:
        res = requests.get(url)
        if res.status_code == 200:
            data = res.json()
            return data['main']['temp'], data['weather'][0]['description'], data['weather'][0]['icon']
    except: pass
    return None, None, None

def get_nearby_parks(lat, lon):
    """Bước 3: Tìm công viên trong bán kính 5km (Bắt mọi loại)"""
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json][timeout:25];
    nwr["leisure"="park"](around:5000,{lat},{lon});
    out center;
    """
    headers = {
        'User-Agent': 'AlphaHorizons_Project_App/1.0 (24122039@student.hcmus.edu.vn)',
        'Accept': '*/*'
    }
    try:
        response = requests.post(overpass_url, data={'data': query}, headers=headers)
        if response.status_code == 200:
            data = response.json()
            parks = []
            for e in data.get('elements', []):
                name = e.get('tags', {}).get('name', 'Công viên (Chưa có tên)')
                p_lat = e.get('lat', e.get('center', {}).get('lat'))
                p_lon = e.get('lon', e.get('center', {}).get('lon'))
                if p_lat and p_lon:
                    parks.append({'name': name, 'lat': p_lat, 'lon': p_lon})
            return parks
    except: pass
    return []

def main():
    city = input("Nhập tên thành phố: ")
    lat, lon = get_coordinates(city)
    
    if not lat:
        print("Không tìm thấy thành phố này!")
        return

    # Lấy dữ liệu
    temp, desc, icon = get_weather(lat, lon)
    parks = get_nearby_parks(lat, lon)

    # --- IN KẾT QUẢ RA CONSOLE ---
    print("\n" + "="*40)
    print(f"City: {city}")
    print(f"Coordinates: ({lat}, {lon})")
    print(f"Weather:")
    if temp is not None:
        print(f"  Temperature: {temp}°C")
        print(f"  - Condition: {desc.capitalize()}")
    else:
        print("  - Lỗi: Không lấy được dữ liệu thời tiết.")
        
    print("Nearby places (Bán kính 5km):")
    if not parks:
        print("  - Không tìm thấy công viên nào.")
    else:
        for i, p in enumerate(parks[:15], 1):
            dist = geodesic((lat, lon), (p['lat'], p['lon'])).meters
            print(f"  {i}. {p['name']} (Cách {dist:.0f}m)")
    print("="*40 + "\n")

    # --- VẼ BẢN ĐỒ ---
    m = folium.Map(location=[lat, lon], zoom_start=13)
    folium.Circle([lat, lon], radius=5000, color='blue', fill=True, fill_opacity=0.05).add_to(m)

    # 1. Vẽ các công viên và đường nối TRƯỚC
    for p in parks[:15]: 
        p_lat, p_lon = p['lat'], p['lon']
        dist = geodesic((lat, lon), (p_lat, p_lon)).meters
        folium.Marker(
            [p_lat, p_lon],
            tooltip=f"{p['name']} ({dist:.0f}m)",
            icon=folium.Icon(color='green', icon='tree-conifer')
        ).add_to(m)
        folium.PolyLine([(lat, lon), (p_lat, p_lon)], color="blue", weight=1.5, opacity=0.4).add_to(m)

    # 2. Vẽ Marker thời tiết tại tâm SAU CÙNG để nó đè lên trên tất cả
    if icon:
        # Đã đổi sang HTTPS để trình duyệt không chặn ảnh
        icon_url = f"https://openweathermap.org/img/wn/{icon}@2x.png"
        folium.Marker(
            [lat, lon], 
            popup=f"<b>{city}</b><br>Nhiệt độ: {temp}°C",
            icon=folium.CustomIcon(icon_url, icon_size=(70, 70)) # Phóng to một chút cho dễ thấy
        ).add_to(m)
    else:
        # Nếu mất mạng hoặc lỗi API, vẫn vẽ một điểm đỏ ở giữa
        folium.Marker([lat, lon], popup="Tâm thành phố", icon=folium.Icon(color='red')).add_to(m)

    m.save("ket_qua_ban_do.html")
    print(f"Đã cập nhật file 'ket_qua_ban_do.html'. Bạn mở lại xem icon đã xuất hiện chưa nhé!")

if __name__ == "__main__":
    main()