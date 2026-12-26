import unittest, bot, json
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
class News(unittest.TestCase):
 def test_filter(self):
    for t in ['KPSS-2026/2 Bazı Kamu Kurum ve Kuruluşları','Üniversite KPSS personel alımı','Sürekli işçi alımı','KPSS Ön Lisans Branş Sıralaması','KPSS Ortaöğretim Branş Sıralaması']:
        self.assertFalse(bot.relevant(t,bot.MIN),t)
    for t in ['Sağlık Bakanlığının KPSS-2026/3 yerleştirmesi','KPSS Lisans Branş Bazında Sıralamalar']:
        self.assertTrue(bot.relevant(t,bot.OSYM))
    self.assertTrue(bot.relevant('38.000 Personel İstihdamına İlişkin Duyuru',bot.MIN))
 def test_links(self):
    a=bot.Parser(bot.SOURCES[bot.MIN],bot.MIN)
    a.feed('<a href="/haber">Personel <b>Dağılım</b> Cetveli</a><a href="https://saglik.gov.tr.example.org">Ebelik haberi</a>')
    self.assertEqual(len(a.links),1)
    self.assertEqual(len(bot.merge([],a.links*2,'2026-12-26')),1)
 def test_outage(self):
    old=bot.OUT.read_text(encoding='utf-8-sig')
    def get(url):
        raise TimeoutError()
    with TemporaryDirectory() as d,patch.object(bot,'OUT',Path(d)/'x'),patch.object(bot,'fetch',get),patch.object(bot.sys,'argv',['bot']):
        bot.OUT.write_text(old,encoding='utf8');self.assertFalse(bot.main())
        self.assertEqual(json.loads(bot.OUT.read_text(encoding='utf8')),json.loads(old))
 def test_good(self):
    old=bot.OUT.read_text(encoding='utf-8-sig')
    with TemporaryDirectory() as d,patch.object(bot,'OUT',Path(d)/'x'),patch.object(bot,'fetch',lambda url:('<a href="/a">KPSS Lisans Branş Sıralaması</a>',url)):
        bot.OUT.write_text(old,encoding='utf8')
        self.assertTrue(bot.main());self.assertTrue(bot.main())
        self.assertEqual(len(json.loads(bot.OUT.read_text(encoding='utf8'))['items']),4)
if __name__=='__main__':unittest.main()
