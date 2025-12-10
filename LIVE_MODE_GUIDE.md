# Przewodnik trybu LIVE - Granie na gitarze w czasie rzeczywistym

## Konfiguracja sprzętowa

### Czego potrzebujesz:
1. **Interface audio** (np. Focusrite Scarlett, Behringer, iRig)
2. Gitara z kablem Jack 6.3mm
3. Słuchawki lub monitory studyjne

### Podłączenie:
1. Podłącz gitarę do wejścia instrumentalnego (INPUT/Hi-Z) interface'u
2. Podłącz słuchawki/monitory do wyjścia interface'u
3. Podłącz interface do komputera przez USB

## Jak używać trybu LIVE

### 1. Uruchomienie aplikacji
```bash
uv run main.py
```

### 2. Wybór trybu
- Na górze aplikacji wybierz **"Live Mode (Play guitar)"**
- Pojawią się nowe kontrolki do wyboru urządzeń audio

### 3. Wybór urządzeń
- **Input Device**: Wybierz swój interface gitarowy (np. "Scarlett 2i2")
- **Output Device**: Wybierz wyjście audio (zwykle ten sam interface)
- Kliknij **"🔄 Refresh Devices"** jeśli nie widzisz swojego interface'u

### 4. Ustawienia dźwięku
Przed startem dostosuj parametry amp:
- **Volume (Gain)**: 1-10 (zacznij od 5)
- **Bass**: 0-1 (np. 0.5)
- **Treble**: 0-1 (np. 0.65)
- **Tremolo**: Włącz/wyłącz checkbox i ustaw Speed/Intensity

### 5. Start!
- Kliknij **"▶ START LIVE"**
- Status pokaże: "🎸 LIVE MODE ACTIVE"
- Graj na gitarze - usłyszysz dźwięk przez symulator!

### 6. Dostosowanie w czasie rzeczywistym
- Możesz kręcić pokrętłami (Bass, Treble, Gain) podczas grania
- Zmiany są natychmiastowe!

### 7. Stop
- Kliknij **"⏹ STOP LIVE"** aby zatrzymać

## Tryb FILE (Testowanie na nagraniach)

### Zachowana funkcjonalność:
1. Wybierz **"File Mode (Test on recordings)"**
2. Kliknij **"Load Guitar Track"** i wybierz plik WAV/MP3
3. Ustaw parametry amp
4. Kliknij **"PROCESS AUDIO"**
5. Odtwórz oryginalny lub przetworzony sygnał
6. Zapisany plik: `output.wav`

## Ustawienia opóźnienia (Latency)

### Jeśli słyszysz opóźnienie:
Obecne ustawienie: **blocksize=512** (~11ms przy 44.1kHz)

Możesz zmienić w pliku `gui.py` linijka ~188:
```python
blocksize=512,  # Zmniejsz do 256 lub 128 dla mniejszego opóźnienia
```

**Uwaga**: Mniejszy blocksize = mniejsze opóźnienie, ale większe obciążenie CPU

### Optymalne ustawienia blocksize:
- **512** - dobry balans (domyślnie)
- **256** - niskie opóźnienie (~5.8ms)
- **128** - bardzo niskie opóźnienie (~2.9ms) - wymaga mocnego CPU

## Rozwiązywanie problemów

### Nie widzę mojego interface'u
1. Upewnij się, że interface jest podłączony
2. Kliknij "🔄 Refresh Devices"
3. Sprawdź czy interface działa w innych aplikacjach

### Słyszę przesterowanie/clipping
1. Zmniejsz **Volume (Gain)**
2. Zmniejsz głośność gitary (potencjometr volume na gitarze)
3. Sprawdź czy interface nie ma włączonego PAD/-10dB

### Słyszę artefakty/trzaski
1. Zwiększ blocksize (512 → 1024)
2. Zamknij inne aplikacje audio
3. Sprawdź ustawienia buffer size w systemie

### Brak dźwięku
1. Sprawdź czy wybrałeś prawidłowe urządzenia
2. Sprawdź głośność interface'u
3. Upewnij się że kliknąłeś "START LIVE"
4. Sprawdź monitoring w interface'u (niektóre mają przełącznik Direct Monitoring)

## Wskazówki dla najlepszego brzmienia

1. **Gain Staging**: Zacznij od Volume=5, potem zwiększaj/zmniejszaj
2. **Bass**: 0.4-0.6 dla klarownego dźwięku rytmicznego
3. **Treble**: 0.6-0.75 dla wyrazistości i "crunch"
4. **Tremolo**: Depth=0.3-0.5, Speed=4-6 Hz dla klasycznego brzmienia

## Cieszcie się grą! 🎸
