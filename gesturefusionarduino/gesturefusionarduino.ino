const int LED_PIN = 2;
const int BUZZER_PIN = 4;
const int ACTIVE_BUZZER = true;
const int BEEP_FREQ = 3000;

void buzzerOn(){
  if (ACTIVE_BUZZER) digitalWrite(BUZZER_PIN, HIGH);
  else tone(BUZZER_PIN, BEEP_FREQ);
}

void buzzerOff(){
  if (!ACTIVE_BUZZER) noTone(BUZZER_PIN);
  digitalWrite(BUZZER_PIN, LOW);
}

void pulse(int ms) {
  digitalWrite(LED_PIN, HIGH);
  buzzerOn();
  delay(ms);
  buzzerOff();
  digitalWrite(LED_PIN, LOW);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(200);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);
}


void loop(){
  if (Serial.available() > 0){
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "OK")       { pulse(150); Serial.println("ACK");}
    else if (cmd == "Deny") { pulse(1000); Serial.println("ACK");}
    else if (cmd == "Ping") {Serial.println("Pong");}
    else  {Serial.println("ERR");}
  }
}