<form method="post">
  <input type="text" name="textValue" placeholder="Digite sua busca..." required>
  <button type="submit">Buscar</button>
</form>

<?php
if ($_SERVER['REQUEST_METHOD'] === 'POST' && !empty($_POST['textValue'])) {
  $text = $_POST['textValue'];

  // 1. Obter embedding
  $ch = curl_init("http://localhost:8000/embed");
  curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
  curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode(["text" => $text]));
  curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
  curl_setopt($ch, CURLOPT_TIMEOUT, 30); // Timeout de 30 segundos

  $embedRes = json_decode(curl_exec($ch), true);

  if (isset($embedRes['embedding'])) {
    // 2. Consultar Solr
    $solrQuery = [
      "query" => "{!knn f=vector topK=2}" . json_encode($embedRes['embedding']),
      "fields" => ["id", "title", "score"]
    ];

    $ch = curl_init("http://localhost:8983/solr/biblio/select");
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($solrQuery));
    curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
    curl_setopt($ch, CURLOPT_TIMEOUT, 30); // Timeout de 30 segundos

    $solrRes = json_decode(curl_exec($ch), true);

    // 3. Exibir resultados
    if (!empty($solrRes['response']['docs'])) {
      echo "<p>Query de busca: " . htmlspecialchars($text) . "</p>";
      echo "<p>Total de resultados: " . $solrRes['response']['numFound'] . "</p>";
      echo "<h3>Resultados:</h3> ";
      foreach ($solrRes['response']['docs'] as $doc) {
        echo "<div>";
        echo "<strong>ID:</strong> " . ($doc['id'] ?? 'N/A') . "<br>";
        echo "<strong>Título:</strong> " . (is_array($doc['title']) ? $doc['title'][0] : $doc['title']) . "<br>";
        echo "<strong>Score:</strong> " . $doc['score'] . "<br><hr>";
        echo "</div>";
      }
    } else {
      echo "Nenhum resultado encontrado ou erro na conexão.";
    }
  }
}
?>