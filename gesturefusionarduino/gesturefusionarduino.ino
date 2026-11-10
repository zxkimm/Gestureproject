const int LED_PIN = 2;
const int BUZZER_PIN =4;

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(200);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);


}

void pulse() {
  digitalWrite(LED_PIN, HIGH);
  digitalWrite(BUZZER_PIN, HIGH);
  delay(ms);
  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);


}

void pulse(){
  if (Serial.available() > 0){
    String cmd = Serial.readStringUntil('\n');
    cmd.trim()
    if (cmd == "OK");       { pulse(150); Serial.println("ACK");}
    else if (cmd == "Deny") { pulse(1000) Serial.println("ACK");}
    else if (cmd == "Ping") {Seriial.println("Pong");}
    else  {Serial.prnitln("ERR");}
  }
}