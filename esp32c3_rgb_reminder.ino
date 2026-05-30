#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

#define PIN_R 3
#define PIN_G 4
#define PIN_B 5
#define COMMON_ANODE false

const int freq = 5000;
const int resolution = 8;

static const char *BLE_NAME = "CC-Reminder";
static const char *SERVICE_UUID = "4f5e6d28-6d0c-4d16-a621-45a7d8d4f001";
static const char *COMMAND_UUID = "4f5e6d28-6d0c-4d16-a621-45a7d8d4f002";

enum LedState { STATE_IDLE, STATE_WORKING, STATE_INTERACT };

LedState currentState = STATE_IDLE;
volatile bool pendingStateUpdate = false;
volatile bool pendingStatusPublish = false;
volatile LedState pendingState = STATE_IDLE;

BLECharacteristic *commandCharacteristic = nullptr;
BLEServer *bleServer = nullptr;

void writeColor(uint8_t r, uint8_t g, uint8_t b) {
  if (COMMON_ANODE) { r = 255 - r; g = 255 - g; b = 255 - b; }
  ledcWrite(PIN_R, r);
  ledcWrite(PIN_G, g);
  ledcWrite(PIN_B, b);
}

void applyStateColor(LedState state) {
  switch (state) {
    case STATE_INTERACT: writeColor(255, 0, 0); break;
    case STATE_WORKING:  writeColor(0, 0, 255); break;
    case STATE_IDLE:
    default:             writeColor(0, 255, 0); break;
  }
}

const char *stateName(LedState state) {
  switch (state) {
    case STATE_INTERACT: return "INTERACT";
    case STATE_WORKING:  return "WORKING";
    case STATE_IDLE:
    default:             return "IDLE";
  }
}

void publishStatus() {
  if (commandCharacteristic == nullptr) return;
  commandCharacteristic->setValue(stateName(currentState));
  commandCharacteristic->notify();
}

void setState(LedState state) {
  currentState = state;
  applyStateColor(currentState);
  publishStatus();
  Serial.print("STATE -> ");
  Serial.println(stateName(currentState));
}

class CommandCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *characteristic) override {
    String raw = characteristic->getValue();
    Serial.print("onWrite: '");
    Serial.print(raw);
    Serial.print("' len=");
    Serial.println(raw.length());

    String cmd;
    for (size_t i = 0; i < raw.length(); i++) {
      char c = raw.charAt(i);
      if (c != '\0' && c != '\r' && c != '\n') cmd += c;
    }
    cmd.trim();
    cmd.toUpperCase();

    if (cmd == "IDLE") {
      pendingState = STATE_IDLE; pendingStateUpdate = true;
    } else if (cmd == "WORKING") {
      pendingState = STATE_WORKING; pendingStateUpdate = true;
    } else if (cmd == "INTERACT") {
      pendingState = STATE_INTERACT; pendingStateUpdate = true;
    } else if (cmd == "STATUS") {
      pendingStatusPublish = true;
    }
  }
};

class ServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer *server) override { Serial.println("BLE connected"); }
  void onDisconnect(BLEServer *server) override {
    Serial.println("BLE disconnected");
    BLEDevice::startAdvertising();
  }
};

void processPendingCommands() {
  if (pendingStateUpdate) {
    pendingStateUpdate = false;
    setState(pendingState);
  }
  if (pendingStatusPublish) {
    pendingStatusPublish = false;
    publishStatus();
    Serial.print("STATUS -> ");
    Serial.println(stateName(currentState));
  }
}

void setupBle() {
  BLEDevice::init(BLE_NAME);
  bleServer = BLEDevice::createServer();
  bleServer->setCallbacks(new ServerCallbacks());

  BLEService *service = bleServer->createService(SERVICE_UUID);

  commandCharacteristic = service->createCharacteristic(
      COMMAND_UUID,
      BLECharacteristic::PROPERTY_READ |
      BLECharacteristic::PROPERTY_WRITE |
      BLECharacteristic::PROPERTY_NOTIFY);

  commandCharacteristic->setCallbacks(new CommandCallbacks());
  commandCharacteristic->setValue("IDLE");

  service->start();

  BLEAdvertising *advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(SERVICE_UUID);
  advertising->setScanResponse(true);
  BLEDevice::startAdvertising();

  Serial.println("BLE started");
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_R, freq, resolution);
  ledcAttach(PIN_G, freq, resolution);
  ledcAttach(PIN_B, freq, resolution);
  applyStateColor(STATE_IDLE);
  setupBle();
  setState(STATE_IDLE);
}

void loop() {
  processPendingCommands();
  delay(10);
}
