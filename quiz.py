# quiz.py
import sys
import os
import random

class QuizSlowek:
    def __init__(self, sciezka_pliku):
        self.sciezka_pliku = sciezka_pliku
        self.lista_par = []

    def wczytaj_slowa(self):
        if not os.path.exists(self.sciezka_pliku):
            raise FileNotFoundError(f"Nie znaleziono pliku: {self.sciezka_pliku}")

        with open(self.sciezka_pliku, "r", encoding="utf-8") as plik:
            for linia in plik:
                linia = linia.strip()
                if linia:
                    czesci = linia.split('\t', maxsplit=1)
                    if len(czesci) == 2:
                        self.lista_par.append(tuple(czesci))

    def uruchom_quiz(self):
        if not self.lista_par:
            print("Brak słówek do quizu.")
            return


        runda = 1
        pozostale = self.lista_par[:]
        random.shuffle(pozostale)

        while pozostale:
            print(f"\n🔁 Runda {runda} — pozostało {len(pozostale)} słówek do opanowania.")
            bledne = []
            punkty = 0

            for i, (haslo, definicja) in enumerate(pozostale, 1):
                print(f"\n{i}/{len(pozostale)} Definicja: {definicja}")
                odpowiedz = input("Twoja odpowiedź (wpisz 'exit' by przerwać):  (á é í ó ú ü ñ Á É Í Ó Ú Ü Ñ ¡ ¿) ").strip()

                if odpowiedz.lower() == 'exit':
                    print("\nQuiz zakończony przez użytkownika.")
                    return

                if odpowiedz.lower() == haslo.lower():
                    print("✅ Poprawnie!")
                    punkty += 1
                else:
                    print(f"❌ Niepoprawnie. Poprawna odpowiedź: {haslo}")
                    bledne.append((haslo, definicja))

            print(f"\n🎯 Wynik rundy {runda}: {punkty}/{len(pozostale)} poprawnych")
            pozostale = bledne
            runda += 1

        print("\n🏆 Brawo! Opanowałeś wszystkie słówka!")



if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Użycie: python quiz.py <ścieżka_do_pliku_z_słówkami>")
    else:
        sciezka = sys.argv[1]
        quiz = QuizSlowek(sciezka)
        try:
            quiz.wczytaj_slowa()
            quiz.uruchom_quiz()
        except Exception as e:
            print(f"Błąd: {e}")