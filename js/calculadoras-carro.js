document.addEventListener('DOMContentLoaded', function () {
  const form = document.getElementById('calcForm');
  const result = document.getElementById('resultado');
  const resultWrap = document.getElementById('resultadoWrap');

  // Suporte a botoes de cenario rapido (presets)
  document.querySelectorAll('.preset-btn[data-preset]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      try {
        const values = JSON.parse(btn.getAttribute('data-preset'));
        Object.keys(values).forEach(function (id) {
          const el = document.getElementById(id);
          if (el) el.value = values[id];
        });
        if (form) form.dispatchEvent(new Event('submit', { cancelable: true }));
      } catch (e) {}
    });
  });

  if (!form || !result) return;

  const money = function (value) {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value);
  };

  const number = function (id) {
    const el = document.getElementById(id);
    return el ? Number(el.value || 0) : 0;
  };

  const show = function (html) {
    result.innerHTML = html;
    if (resultWrap) resultWrap.style.display = 'block';
  };

  const kpiGrid = function (kpis) {
    return '<div class="calc-kpi-grid">' + kpis.map(function (k) {
      return '<div class="calc-kpi ' + (k.highlight ? 'calc-kpi--highlight' : '') + '">' +
        '<span class="calc-kpi__label">' + k.label + '</span>' +
        '<span class="calc-kpi__value">' + k.value + '</span>' +
        '</div>';
    }).join('') + '</div>';
  };

  form.addEventListener('submit', function (event) {
    event.preventDefault();

    const type = form.dataset.calc;

    if (type === 'custo-mensal') {
      const precoCarro = number('precoCarro');
      const taxaDepreciacao = number('taxaDepreciacao') / 100;
      const kmMes = number('kmMes');
      const consumo = number('consumo');
      const precoCombustivel = number('precoCombustivel');
      const seguroMensal = number('seguroMensal');
      const manutencaoMensal = number('manutencaoMensal');
      const ipvaAnual = number('ipvaAnual');

      if (consumo <= 0 || kmMes <= 0) {
        show('<p>Informe km por mês e consumo maiores que zero.</p>');
        return;
      }

      const depreciacaoMensal = (precoCarro * taxaDepreciacao) / 12;
      const combustivelMensal = (kmMes / consumo) * precoCombustivel;
      const ipvaMensal = ipvaAnual / 12;

      const custoMensal = combustivelMensal + seguroMensal + manutencaoMensal + ipvaMensal + depreciacaoMensal;
      const custoAnual = custoMensal * 12;
      const custoKm = custoMensal / kmMes;

      const items = [
        { name: 'Combustível', value: combustivelMensal },
        { name: 'Seguro', value: seguroMensal },
        { name: 'Manutenção', value: manutencaoMensal },
        { name: 'IPVA (mensal)', value: ipvaMensal },
        { name: 'Depreciação', value: depreciacaoMensal }
      ];

      const mostExpensive = items.reduce(function (prev, curr) {
        return prev.value > curr.value ? prev : curr;
      });
      const percentage = custoMensal > 0 ? (mostExpensive.value / custoMensal) * 100 : 0;

      const html = kpiGrid([
        { label: 'Custo Mensal Total', value: money(custoMensal), highlight: true },
        { label: 'Custo Anual', value: money(custoAnual) },
        { label: 'Custo por km', value: money(custoKm) }
      ]) +
      '<div class="article-table-wrap"><table class="article-table"><thead><tr><th>Categoria</th><th>Por mês</th><th>% do total</th></tr></thead><tbody>' +
      items.map(function (i) {
        const pct = custoMensal > 0 ? ((i.value / custoMensal) * 100).toFixed(1) : '0.0';
        return '<tr><td>' + i.name + '</td><td><strong>' + money(i.value) + '</strong></td><td>' + pct + '%</td></tr>';
      }).join('') +
      '</tbody></table></div>' +
      '<div class="data-note"><strong>Diagnóstico:</strong> seu maior peso hoje é <strong>' + mostExpensive.name + '</strong> (' + percentage.toFixed(1) + '% do orçamento do carro).</div>';

      show(html);
      return;
    }

    if (type === 'gasto-combustivel') {
      const kmMes = number('kmMes');
      const consumo = number('consumo');
      const precoCombustivel = number('precoCombustivel');

      if (consumo <= 0 || kmMes <= 0) {
        show('<p>Informe quilometragem e consumo maiores que zero.</p>');
        return;
      }

      const litrosMes = kmMes / consumo;
      const mensal = litrosMes * precoCombustivel;
      const custoKm = mensal / kmMes;

      show(kpiGrid([
        { label: 'Gasto Mensal', value: money(mensal), highlight: true },
        { label: 'Gasto Anual', value: money(mensal * 12) },
        { label: 'Litros/mês', value: litrosMes.toFixed(1) + ' L' },
        { label: 'Combustível/km', value: money(custoKm) }
      ]));
      return;
    }

    if (type === 'custo-km') {
      const combustivel = number('combustivel');
      const manutencao = number('manutencao');
      const seguro = number('seguro');
      const ipva = number('ipva');
      const depreciacao = number('depreciacao');
      const km = number('km');

      if (km <= 0) {
        show('<p>Informe km rodados no mês maior que zero.</p>');
        return;
      }

      const totalMes = combustivel + manutencao + seguro + ipva + depreciacao;
      const custoKm = totalMes / km;
      const custo100Km = custoKm * 100;
      const referenciaApp = custoKm * 1.45;

      show(kpiGrid([
        { label: 'Custo Real por km', value: money(custoKm), highlight: true },
        { label: 'Custo a cada 100 km', value: money(custo100Km) },
        { label: 'Custo Mensal Total', value: money(totalMes) },
        { label: 'Mínimo p/ Lucro (App)', value: money(referenciaApp) + '/km' }
      ]) + '<div class="data-note"><strong>Referência prática:</strong> para motoristas de aplicativo ou reembolso corporativo, considere ao menos <strong>' + money(referenciaApp) + '/km</strong> para cobrir desgaste e sobrar margem líquida.</div>');
      return;
    }

    if (type === 'viagem-carro' || type === 'combustivel-viagem') {
      const distancia = number('distancia');
      const consumo = number('consumo');
      const precoCombustivel = number('precoCombustivel');
      const pedagios = number('pedagios');

      if (consumo <= 0 || distancia <= 0) {
        show('<p>Informe distância e consumo maiores que zero.</p>');
        return;
      }

      const litros = distancia / consumo;
      const combustivel = litros * precoCombustivel;
      const total = combustivel + pedagios;

      show(kpiGrid([
        { label: 'Custo Total da Viagem', value: money(total), highlight: true },
        { label: 'Só Combustível', value: money(combustivel) },
        { label: 'Litros Necessários', value: litros.toFixed(1) + ' L' },
        { label: 'Custo por km', value: money(total / distancia) }
      ]) + '<div class="data-note"><strong>Ida e volta:</strong> se o trajeto tiver retorno nas mesmas condições, reserve <strong>' + money(total * 2) + '</strong>.</div>');
      return;
    }

    if (type === 'viagem-com-pedagio') {
      const distancia = number('distancia');
      const consumo = number('consumo');
      const precoCombustivel = number('precoCombustivel');
      const pedagios = number('pedagios');

      if (consumo <= 0 || distancia <= 0) {
        show('<p>Informe distância e consumo maiores que zero.</p>');
        return;
      }

      const litros = distancia / consumo;
      const combustivel = litros * precoCombustivel;
      const total = combustivel + pedagios;

      show(kpiGrid([
        { label: 'Total (Combustível + Pedágio)', value: money(total), highlight: true },
        { label: 'Combustível (' + litros.toFixed(1) + ' L)', value: money(combustivel) },
        { label: 'Pedágios', value: money(pedagios) },
        { label: 'Ida e Volta Estimada', value: money(total * 2) }
      ]));
      return;
    }

    if (type === 'carro-vs-uber') {
      const kmMes = number('kmMes');
      const uberKm = number('uberKm');
      const custoCarroMensal = number('custoCarroMensal');
      const custoUber = kmMes * uberKm;
      const diferenca = Math.abs(custoCarroMensal - custoUber);

      show(kpiGrid([
        { label: 'Custo Mensal Uber/99', value: money(custoUber), highlight: custoUber <= custoCarroMensal },
        { label: 'Custo Mensal Carro', value: money(custoCarroMensal), highlight: custoCarroMensal < custoUber },
        { label: 'Diferença Mensal', value: money(diferenca) },
        { label: 'Diferença em 1 Ano', value: money(diferenca * 12) }
      ]) + '<div class="data-note"><strong>Resultado:</strong> ' + (custoUber < custoCarroMensal
        ? 'Usar <strong>Uber/99</strong> economiza cerca de <strong>' + money(diferenca) + '/mês</strong> neste cenário.'
        : 'Manter o <strong>carro próprio</strong> sai cerca de <strong>' + money(diferenca) + '/mês</strong> mais barato neste cenário.') + '</div>');
      return;
    }

    if (type === 'financiamento') {
      const valorCarro = number('valorCarro');
      const entrada = number('entrada');
      const taxaJuros = number('taxaJuros') / 100;
      const prazo = number('prazo');

      const principal = Math.max(valorCarro - entrada, 0);
      if (principal <= 0 || prazo <= 0) {
        show('<p>Informe valores válidos para valor financiado e prazo.</p>');
        return;
      }

      const parcela = taxaJuros > 0
        ? principal * (taxaJuros * Math.pow(1 + taxaJuros, prazo)) / (Math.pow(1 + taxaJuros, prazo) - 1)
        : principal / prazo;
      const custoTotal = parcela * prazo;
      const jurosTotal = custoTotal - principal;

      show(kpiGrid([
        { label: 'Parcela Estimada', value: money(parcela), highlight: true },
        { label: 'Total Financiado', value: money(custoTotal) },
        { label: 'Juros Pagos', value: money(jurosTotal) },
        { label: 'Custo Final (c/ Entrada)', value: money(custoTotal + entrada) }
      ]));
      return;
    }

    if (type === 'depreciacao') {
      const precoCarro = number('precoCarro');
      const idade = number('idade');
      const categoria = document.getElementById('categoria') ? document.getElementById('categoria').value : 'popular';
      const kmAnual = number('kmAnual');

      const getRate = function (age, cat, mil, scenario) {
        let base = 0.10;
        if (age < 1) base = 0.18;
        else if (age < 3) base = 0.12;
        else if (age < 5) base = 0.09;
        else base = 0.06;

        if (cat === 'premium') base += 0.03;
        if (cat === 'suv') base += 0.01;
        if (cat === 'popular') base -= 0.01;

        if (mil > 25000) base += 0.04;
        else if (mil > 15000) base += 0.015;

        if (scenario === 'cons') return base * 0.7;
        if (scenario === 'aggr') return base * 1.35;
        return base;
      };

      const rateReal = getRate(idade, categoria, kmAnual, 'real');
      const rateCons = getRate(idade, categoria, kmAnual, 'cons');
      const rateAggr = getRate(idade, categoria, kmAnual, 'aggr');

      const perdaReal = precoCarro * rateReal;
      const valor1ano = precoCarro - perdaReal;
      const valor2anos = valor1ano * (1 - getRate(idade + 1, categoria, kmAnual, 'real'));

      show(kpiGrid([
        { label: 'Perda Estimada (12 meses)', value: money(perdaReal), highlight: true },
        { label: 'Perda Mensal Média', value: money(perdaReal / 12) },
        { label: 'Valor em 1 Ano', value: money(valor1ano) },
        { label: 'Valor em 2 Anos', value: money(valor2anos) }
      ]) + '<div class="data-note"><strong>Cenários:</strong> Conservador: ' + money(precoCarro * rateCons) + ' | Realista: ' + money(perdaReal) + ' | Agressivo: ' + money(precoCarro * rateAggr) + '</div>');
      return;
    }

    if (type === 'custo-anual') {
      const seguro = number('seguro');
      const manutencao = number('manutencao');
      const combustivel = number('combustivel');
      const ipva = number('ipva');
      const total = seguro + manutencao + combustivel + ipva;

      show(kpiGrid([
        { label: 'Custo Anual Total', value: money(total), highlight: true },
        { label: 'Média Mensal', value: money(total / 12) },
        { label: 'Custo Semanal', value: money(total / 52) }
      ]));
      return;
    }

    if (type === 'custo-por-ano') {
      const precoCarro = number('precoCarro');
      const anos = number('anos');

      if (anos <= 0) {
        show('<p>Informe anos de uso maior que zero.</p>');
        return;
      }

      const anual = precoCarro / anos;
      show(kpiGrid([
        { label: 'Custo Médio Anual do Bem', value: money(anual), highlight: true },
        { label: 'Equivalente Mensal', value: money(anual / 12) }
      ]));
      return;
    }

    if (type === 'ipva') {
      const valorVenal = number('valorVenal');
      const estadoSelect = document.getElementById('estado');

      if (!estadoSelect || !estadoSelect.value) {
        show('<p>Selecione um estado.</p>');
        return;
      }

      const estadoPartes = estadoSelect.value.split('-');
      const aliquota = parseFloat(estadoPartes[1]) / 100;
      const ipvaCalculado = valorVenal * aliquota;

      show(kpiGrid([
        { label: 'IPVA Estimado (' + estadoPartes[0] + ')', value: money(ipvaCalculado), highlight: true },
        { label: 'Alíquota Aplicada', value: estadoPartes[1] + '%' },
        { label: 'Reserva Mensal', value: money(ipvaCalculado / 12) }
      ]));
      return;
    }

    if (type === 'seguro-mensal') {
      const seguroAnual = number('seguroAnual');
      show(kpiGrid([
        { label: 'Seguro Mensal', value: money(seguroAnual / 12), highlight: true },
        { label: 'Valor Anual', value: money(seguroAnual) },
        { label: 'Custo por Dia', value: money(seguroAnual / 365) }
      ]));
      return;
    }

    if (type === 'manutencao-anual') {
      const revisoes = number('revisoes');
      const custoPorRevisao = number('custoPorRevisao');
      const pneus = number('pneus');
      const imprevistos = number('imprevistos');
      const total = revisoes * custoPorRevisao + pneus + imprevistos;

      show(kpiGrid([
        { label: 'Manutenção Anual Total', value: money(total), highlight: true },
        { label: 'Reserva Mensal Recomendada', value: money(total / 12) },
        { label: 'Revisões no Ano', value: money(revisoes * custoPorRevisao) }
      ]) + '<div class="data-note"><strong>Dica de controle:</strong> separe <strong>' + money(total / 12) + ' por mês</strong> em uma reserva dedicada para não ser pego de surpresa na revisão ou na troca de pneus.</div>');
      return;
    }

    if (type === 'troca-oleo') {
      const trocas = number('trocas');
      const custoTroca = number('custoTroca');
      const total = trocas * custoTroca;

      show(kpiGrid([
        { label: 'Custo Anual c/ Óleo', value: money(total), highlight: true },
        { label: 'Reserva Mensal', value: money(total / 12) }
      ]));
      return;
    }

    show('<p>Calculadora não configurada.</p>');
  });
});
