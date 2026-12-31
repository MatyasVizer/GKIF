<?php

declare(strict_types=1);

require __DIR__ . '/../vendor/autoload.php';

// The public website on which people look up departures and buy a crossing.

$timeLimit = (int) getenv('SITE_BACKEND_TIMEOUT_SECONDS');
$retries = (int) getenv('HTTP_RETRIES');

function outOfTime(string $page, string $upstream, string $elapsed): RuntimeException
{
    return new RuntimeException("ERR_SITE_BACKEND_TIMEOUT: page {$page} shown without data, {$upstream} silent for {$elapsed}");
}

function turnedDown(string $basket, string $hour): RuntimeException
{
    return new RuntimeException("ERR_SITE_BASKET_EMPTIED: basket {$basket} was emptied at {$hour}");
}

$app = Slim\Factory\AppFactory::create();
$handler = fn ($request, $response) => $response->withStatus(200);

$app->post('/v1/trip-baskets', $handler);
$app->get('/v1/trip-baskets/{basketId}', $handler);

$app->run();
