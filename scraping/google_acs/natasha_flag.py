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


# -*- coding: utf-8-*-

file = open(path_folder + 'teg.txt', 'r', encoding='utf-8')
text_teg = file.read()
file.close()

doc_teg = Doc(text_teg)
doc_teg.segment(segmenter)  # Происходит сегментация текста на предложения.
doc_teg.tag_morph(morph_tagger)
for token in doc_teg.tokens:
  token.lemmatize(morph_vocab) # отнормализировали, то есть взяли начальную форму слова с маленькой буквы


normalized_words_teg = [token.lemma for token in doc_teg.tokens]
teg_words_set = set(normalized_words_teg)

def get_post_flag(text):
    doc = Doc(text)
    doc.segment(segmenter)  # Происходит сегментация текста на предложения.
    doc.tag_morph(morph_tagger)  # Выполняется морфологический анализ слов в тексте
    # doc.parse_syntax(syntax_parser) # Производится синтаксический анализ предложений
    # doc.tag_ner(ner_tagger) # Выполняется извлечение именованных сущностей
    '''После выполнения этих шагов, объект doc содержит информацию о сегментированных предложениях,
    морфологических характеристиках слов, синтаксической структуре предложений и извлеченных именованных сущностях. '''

    for token in doc.tokens:
        token.lemmatize(morph_vocab)  # отнормализировали, то есть взяли начальную форму слова с маленькой буквы

    normalized_words = [token.lemma for token in doc.tokens]
    news_words_set = set(normalized_words)
    inter_set = news_words_set.intersection(teg_words_set)
    print(len(inter_set))
    if len(inter_set) < 3:
        out = open(path_folder + 'title_teg.txt', 'a')
        out.write("Отфильтрованная новость: " + text + " Найденые теги: \n")
        for i in inter_set:
            out.write(i + "\n")
        out.write("\n\n------------------------\n\n")
        out.close()
    return len(inter_set) >= 3


#print(get_post_flag(text))
