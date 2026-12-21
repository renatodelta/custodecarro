/**
 * Configuracao centralizada de tags de afiliados do Custo de Carro.
 * Preencha seus IDs abaixo para aplicar automaticamente em todos os links do site.
 */
(function () {
  var AFFILIATE_CONFIG = {
    amazonTag: '', // Ex.: 'custodecarro-20'
    shopeeSubId: '', // Ex.: 'custodecarro'
  };

  document.addEventListener('DOMContentLoaded', function () {
    var links = document.querySelectorAll('a[data-aff-network]');
    links.forEach(function (link) {
      var network = link.getAttribute('data-aff-network');
      if (network === 'amazon' && AFFILIATE_CONFIG.amazonTag) {
        try {
          var url = new URL(link.href);
          url.searchParams.set('tag', AFFILIATE_CONFIG.amazonTag);
          link.href = url.toString();
        } catch (e) {}
      }
      if (network === 'shopee' && AFFILIATE_CONFIG.shopeeSubId) {
        try {
          var sUrl = new URL(link.href);
          sUrl.searchParams.set('utm_source', AFFILIATE_CONFIG.shopeeSubId);
          link.href = sUrl.toString();
        } catch (e) {}
      }
    });
  });
})();
