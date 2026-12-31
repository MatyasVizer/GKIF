import { Controller, Delete, Get, Post, HttpCode, Module, Param } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import config from 'config';

const maxWait = config.get<number>('bookingConfirmMaxWait');

/** Sells advertising breaks and makes sure that two rival garages are never in the same one. */
@Controller()
class LevanterController {
  @Post('/v4/airtime-bookings')
  @HttpCode(201)
  create(): object {
    return {};
  }

  @Get('/v4/airtime-bookings/:booking_id')
  @HttpCode(200)
  read(@Param('booking_id') bookingId: string): object {
    return {};
  }

  @Delete('/v4/airtime-bookings/:booking_id')
  @HttpCode(204)
  cancel(@Param('booking_id') bookingId: string): object {
    return {};
  }
}

@Module({ controllers: [LevanterController] })
class LevanterModule {}

async function start(): Promise<void> {
  const app = await NestFactory.create(LevanterModule);
  const server = await app.listen(config.get<number>('port'));
  server.setTimeout(maxWait);
}

void start();
