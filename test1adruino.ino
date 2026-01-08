#include <WiFi.h>
#include <HTTPClient.h>
#include <HardwareSerial.h>

// Khai báo hàm
// bool checkAPIConnection();
void sendToServer(String data);
String receiveTemperatureFromAPI();
// Cấu hình WiFi và API
const char* ssid = "FAI-Students";
const char* password = "Fai@@112018";
const char* serverName = "http://10.22.185.58:5000/data"; // Địa chỉ API Flask
const char* receiveServerName = "http://10.22.185.58:5000/predict-temperature";

HardwareSerial mySerial(2);

void setup() {
    Serial.begin(115200);     // Serial Monitor tốc độ 115200
    mySerial.begin(9600, SERIAL_8N1, 16, 17); // UART2 TX=17, RX=16 (pin của ESP32)
    Serial.println("ESP32 UART Test Program"); // In thông báo khởi động

    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
        delay(1000);
        Serial.println("Connecting to WiFi...");
    }

    Serial.println("Connected to WiFi");

    // In địa chỉ IP của ESP32 sau khi kết nối
    Serial.print("ESP32 IP Address: ");
    Serial.println(WiFi.localIP());

    // Kiểm tra kết nối với API
    // if (checkAPIConnection()) {
    //     Serial.println("Connected to API successfully!");
    // } else {
    //     Serial.println("Failed to connect to API.");
    // }

      // Nhận dữ liệu nhiệt độ từ API
  String receivedTemperature = receiveTemperatureFromAPI();
  if (receivedTemperature.length() > 0) {
    Serial.println("Received temperature from API: " + receivedTemperature);
    // ... (xử lý dữ liệu nhiệt độ nhận được từ API)
  } else {
    Serial.println("Failed to receive temperature from API.");
  }

  delay(1000); // Kiểm tra UART và API mỗi 1 giây
}


void loop() {
    // Kiểm tra dữ liệu UART từ 8051
    if (mySerial.available()) {
        String data = mySerial.readString(); // Đọc chuỗi từ UART
        data.trim(); // Loại bỏ khoảng trắng thừa

        Serial.print("Received data: ");
        Serial.println(data); // In dữ liệu nhận được lên Serial Monitor

        // Tìm vị trí của số nhiệt độ
        int startIdx = data.indexOf(':') + 1; // Vị trí sau dấu ":"
        int endIdx = data.indexOf('C');       // Vị trí trước chữ "C"

        if (startIdx > 0 && endIdx > startIdx) {
            String temperatureStr = data.substring(startIdx, endIdx); // Trích xuất nhiệt độ
            temperatureStr.trim(); // Loại bỏ khoảng trắng nếu có

            // Kiểm tra nếu giá trị nhiệt độ hợp lệ
            float temperature = temperatureStr.toFloat();
            if (temperature == 0 && temperatureStr != "0") {
                Serial.println("Invalid temperature value extracted. Skipping send.");
                return;
            }

            // Gửi dữ liệu hợp lệ lên API
            sendToServer(String(temperature, 2)); // Chuyển đổi thành chuỗi với 2 chữ số thập phân
        } else {
            Serial.println("Failed to extract temperature. Skipping send.");
        }
    }

    delay(100); // Kiểm tra UART mỗi 100ms
}


// bool checkAPIConnection() {
//     HTTPClient http;
//     http.begin(serverName);
//     http.addHeader("Content-Type", "application/json");

//     // Gửi một yêu cầu POST kiểm tra kết nối
//     String testData = "{\"temperature\": \"0\"}";
//     int httpCode = http.POST(testData);

//     bool success = false;

//     if (httpCode > 0) {
//         if (httpCode == 200) {
//             success = true;
//         }
//         String response = http.getString();
//         Serial.println("API Test Response: " + response);
//     } else {
//         Serial.println("API Connection Test Failed: " + String(http.errorToString(httpCode).c_str()));
//     }

//     http.end();
//     return success;
// }

void sendToServer(String data) {
    HTTPClient http;
    http.begin(serverName);
    http.addHeader("Content-Type", "application/json");

    // Kiểm tra và chuyển đổi dữ liệu thành số thực (nếu cần)
    float temperature = data.toFloat();
    if (temperature == 0 && data != "0") {
        Serial.println("Invalid temperature value received. Skipping send.");
        return;
    }

    // Tạo chuỗi JSON hợp lệ
    String postData = "{\"temperature\": " + String(temperature, 2) + "}";

    int httpCode = http.POST(postData); // Gửi dữ liệu POST

    // Xử lý kết quả phản hồi
    if (httpCode > 0) {
        String response = http.getString(); // Đọc phản hồi từ server
        Serial.println("Response from server: " + response);

        if (httpCode == 200) {
            Serial.println("Data sent successfully!");
        } else {
            Serial.println("Server responded with an error: HTTP Code " + String(httpCode));
        }
    } else {
        Serial.println("HTTP POST failed, error: " + String(http.errorToString(httpCode).c_str()));
    }

    http.end(); // Kết thúc kết nối HTTP
}

// Hàm mới: Nhận dữ liệu nhiệt độ từ API
String receiveTemperatureFromAPI() {
  HTTPClient http;

  http.begin(receiveServerName);  // Thay đổi URL API nhận dữ liệu
  http.addHeader("Content-Type", "application/json");

  // Gửi yêu cầu GET để lấy dữ liệu nhiệt độ
  int httpCode = http.GET();

  String temperature = "";

  if (httpCode > 0) {
    if (httpCode == 200) {
      String response = http.getString();
      Serial.println("API Response: " + response);

      // Trích xuất giá trị nhiệt độ từ JSON response
      int startIndex = response.indexOf("\"temperature\":") + 16;
      int endIndex = response.indexOf(",", startIndex);
      if (startIndex > 0 && endIndex > startIndex) {
        temperature = response.substring(startIndex, endIndex);
        temperature.trim();
      }
    } else {
      Serial.println("Failed to get temperature from API: HTTP Code " + String(httpCode));
    }
  } else {
    Serial.println("HTTP GET failed, error: " + String(http.errorToString(httpCode).c_str()));
  }

  http.end();
  return temperature;
}

