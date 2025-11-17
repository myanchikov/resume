from natasha import (
    Segmenter, # Segmenter - класс предоставляет сегментацию текста на предложения.
    MorphVocab, # MorphVocab - Этот класс предоставляет базовый словарь морфологии для русского языка.
                # Он используется для обработки морфологии слов.
    NewsEmbedding, #NewsEmbedding - Этот класс предоставляет встроенные вектора для обработки текстов новостей.
                   #Векторные представления используются для работы с моделями глубокого обучения.
    NewsMorphTagger, #NewsMorphTagger - Этот класс выполняет морфологический анализ слов в тексте новостей.
                     # Он помогает определить форму слов и их грамматические характеристики.
    NewsSyntaxParser, # NewsSyntaxParser - Этот класс выполняет синтаксический анализ предложений в тексте новостей.
                      # Он помогает определить структуру предложений и связи между словами.
    NewsNERTagger, # NewsNERTagger - Этот класс выполняет извлечение именованных сущностей (NER) в тексте новостей.
                   # Именованные сущности могут включать в себя такие элементы, как имена, организации, места и другие.
    Doc #Doc в библиотеке Natasha - это структура данных, предоставляющая удобное представление для обработки и хранения результатов анализа текста.
    )
import os
from dotenv import load_dotenv

load_dotenv()
path_folder = os.getenv('path_folder')
# создаем экземпляры классов
segmenter = Segmenter()
morph_vocab = MorphVocab()

emb = NewsEmbedding()
morph_tagger = NewsMorphTagger(emb)
syntax_parser = NewsSyntaxParser(emb)
ner_tagger = NewsNERTagger(emb)


def get_word_set(title):
  doc = Doc(title)
  doc.segment(segmenter)  # Происходит сегментация текста на предложения.
  doc.tag_morph(morph_tagger)  # Выполняется морфологический анализ слов в тексте
  #doc.parse_syntax(syntax_parser) # Производится синтаксический анализ предложений
  doc.tag_ner(ner_tagger) # Выполняется извлечение именованных сущностей
  for token in doc.tokens:
      token.lemmatize(morph_vocab) # отнормализировали, то есть взяли начальную форму слова с маленькой буквы
  imen_set = set()
  for span in doc.spans: # именованные сущности
    if span.type == 'ORG':
        imen_set.add(span.text.lower())
  normalized_words = [token.lemma for token in doc.tokens]
  title_words_set = set(normalized_words)
  return (title_words_set, imen_set)


def get_flag(title1, title2): # возвращает True, если заголовки новостей схожи
    ans1, ans2 = get_word_set(title1), get_word_set(title2)
    title1_set, title2_set, imen1_set, imen2_set = ans1[0], ans2[0], ans1[1], ans2[1]
    title_intersect = title1_set.intersection(title2_set)
    bad_elem = ['«', "»", "в", "на", ':', ',', 'за']
    for elem in bad_elem:
        title_intersect.discard(elem)
    imen_intersect = imen1_set.intersection(imen2_set)
    koef = len(title_intersect) / min(len(title1_set), len(title2_set)) + (len(imen_intersect) - 1) * 0.1
    #print(koef)
    if 0.15 < koef <= 0.3:
        out = open(path_folder + 'not_same_news.txt', 'a')
        out.write("Коэф = " + str(koef) + "\nПочти одинаковые загловки: \n" + title1 + " \n Второй заголовок:\n" + title2 + "\n\n------------------------\n\n")
        out.close()
    if  koef > 0.3:
        out = open(path_folder + 'same_news.txt', 'a')
        out.write("Коэф = " + str(koef) + "\nОдинаковые загловки: \n" + title1 + " \n Второй заголовок:\n" + title2 + "\n\n------------------------\n\n")
        out.close()
    return koef > 0.3


#print(get_flag(title1, title2))
