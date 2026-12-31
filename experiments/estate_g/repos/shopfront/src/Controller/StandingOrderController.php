<?php

namespace App\Controller;

use Symfony\Component\DependencyInjection\Attribute\Autowire;
use Symfony\Component\HttpFoundation\Response;
use Symfony\Component\Routing\Attribute\Route;

/** Standing orders of a shop. */
final class StandingOrderController
{
    public function __construct(
        #[Autowire(param: 'page-part-timeout')] private int $timeLimit,
        #[Autowire(param: 'max-retries')] private int $maxRetries,
        #[Autowire(param: 'services')] private array $services,
    ) {
    }

    #[Route('/v1/standing-orders', methods: ['POST'])]
    public function create(): Response
    {
        return new Response(status: 201);
    }

    #[Route('/v1/standing-orders/{standing_order_no}', methods: ['GET'])]
    public function read(string $standing_order_no): Response
    {
        return new Response(status: 200);
    }

    #[Route('/v1/standing-orders/{standing_order_no}', methods: ['DELETE'])]
    public function cancel(string $standing_order_no): Response
    {
        return new Response(status: 204);
    }
}
